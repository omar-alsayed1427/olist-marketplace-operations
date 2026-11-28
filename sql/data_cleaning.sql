-- =====================================================================
-- data_cleaning.sql  |  builds clean dimension/fact tables from raw_*
-- Mirrors python/01_clean_data.py; run_sql.py asserts both agree.
-- =====================================================================

-- ---- 1. Dimensions --------------------------------------------------
DROP TABLE IF EXISTS dim_customers;
CREATE TABLE dim_customers AS
SELECT customer_id,
       customer_unique_id,
       printf('%05d', customer_zip_code_prefix) AS customer_zip_code_prefix,  -- restore leading zeros
       LOWER(TRIM(customer_city))               AS customer_city,
       UPPER(TRIM(customer_state))              AS customer_state
FROM raw_customers;

DROP TABLE IF EXISTS dim_sellers;
CREATE TABLE dim_sellers AS
SELECT seller_id,
       printf('%05d', seller_zip_code_prefix) AS seller_zip_code_prefix,
       LOWER(TRIM(seller_city))               AS seller_city,
       UPPER(TRIM(seller_state))              AS seller_state
FROM raw_sellers;

-- Two categories are missing from the official translation table.
DROP TABLE IF EXISTS dim_products;
CREATE TABLE dim_products AS
SELECT p.product_id,
       p.product_category_name,
       COALESCE(t.product_category_name_english,
                CASE p.product_category_name
                     WHEN 'pc_gamer' THEN 'pc_gamer'
                     WHEN 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'portable_kitchen_food_preparers'
                END,
                'unknown')                       AS category_en,            -- NULL category -> 'unknown'
       p.product_name_lenght        AS product_name_length,                 -- fix source typo
       p.product_description_lenght AS product_description_length,
       p.product_photos_qty, p.product_weight_g,
       p.product_length_cm, p.product_height_cm, p.product_width_cm
FROM raw_products p
LEFT JOIN raw_category_translation t USING (product_category_name);

-- ---- 2. Reviews: keep ONE (latest) review per order -------------------
DROP TABLE IF EXISTS fact_reviews;
CREATE TABLE fact_reviews AS
SELECT review_id, order_id, review_score,
       CASE WHEN review_comment_message IS NOT NULL THEN 1 ELSE 0 END AS has_comment,
       review_creation_date, review_answer_timestamp
FROM (
    SELECT r.*,
           ROW_NUMBER() OVER (PARTITION BY order_id
                              ORDER BY review_answer_timestamp DESC) AS rn
    FROM raw_reviews r
)
WHERE rn = 1;

-- ---- 3. Payments: order-level summary ---------------------------------
DROP TABLE IF EXISTS fact_payments_order;
CREATE TABLE fact_payments_order AS
WITH ranked AS (
    SELECT order_id, payment_type,
           ROW_NUMBER() OVER (PARTITION BY order_id
                              ORDER BY payment_value DESC, payment_sequential) AS rn
    FROM raw_payments
)
SELECT p.order_id,
       SUM(p.payment_value)        AS payment_value,
       COUNT(*)                    AS payment_count,
       MAX(p.payment_installments) AS max_installments,
       r.payment_type              AS main_payment_type
FROM raw_payments p
JOIN ranked r ON r.order_id = p.order_id AND r.rn = 1
GROUP BY p.order_id;

-- ---- 4. Order-level fact ----------------------------------------------
DROP TABLE IF EXISTS fact_orders;
CREATE TABLE fact_orders AS
WITH item_agg AS (
    SELECT order_id, COUNT(*) AS n_items, SUM(price) AS items_value,
           SUM(freight_value) AS freight_value,
           COUNT(DISTINCT seller_id) AS n_sellers
    FROM raw_order_items GROUP BY order_id
)
SELECT o.order_id, o.customer_id, c.customer_unique_id, c.customer_state, c.customer_city,
       o.order_status,
       o.order_purchase_timestamp, o.order_approved_at, o.order_delivered_carrier_date,
       o.order_delivered_customer_date, o.order_estimated_delivery_date,
       DATE(o.order_purchase_timestamp)                  AS purchase_date,
       STRFTIME('%Y-%m', o.order_purchase_timestamp)     AS purchase_month,
       CAST(STRFTIME('%Y', o.order_purchase_timestamp) AS INTEGER) AS purchase_year,
       -- delivery metrics (NULL when not delivered)
       JULIANDAY(o.order_delivered_customer_date) - JULIANDAY(o.order_purchase_timestamp)       AS delivery_days,
       JULIANDAY(o.order_delivered_customer_date) - JULIANDAY(o.order_estimated_delivery_date)  AS delay_days,
       CASE WHEN o.order_delivered_customer_date IS NULL THEN NULL
            WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END AS is_late,
       CASE WHEN o.order_status IN ('canceled','unavailable') THEN 0 ELSE 1 END AS is_valid_sale,
       CASE WHEN STRFTIME('%Y-%m', o.order_purchase_timestamp) BETWEEN '2017-01' AND '2018-08' THEN 1 ELSE 0 END AS in_analysis_window,
       CASE WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NULL THEN 1 ELSE 0 END AS dq_delivered_missing_date,
       a.n_items, a.items_value, a.freight_value, a.n_sellers,
       a.items_value + a.freight_value AS order_total,
       pm.payment_value, pm.payment_count, pm.max_installments, pm.main_payment_type,
       rv.review_score
FROM raw_orders o
LEFT JOIN dim_customers c         ON c.customer_id = o.customer_id
LEFT JOIN item_agg a              ON a.order_id = o.order_id
LEFT JOIN fact_payments_order pm  ON pm.order_id = o.order_id
LEFT JOIN fact_reviews rv         ON rv.order_id = o.order_id;

-- ---- 5. Item-level fact (denormalised, one row per order item) ----------
DROP TABLE IF EXISTS fact_order_items;
CREATE TABLE fact_order_items AS
SELECT i.order_id, i.order_item_id, i.product_id, i.seller_id, i.shipping_limit_date,
       i.price, i.freight_value, i.price + i.freight_value AS item_total,
       fo.customer_unique_id, fo.customer_state, fo.customer_city,
       fo.order_status, fo.purchase_date, fo.purchase_month, fo.purchase_year,
       fo.delivery_days, fo.delay_days, fo.is_late, fo.is_valid_sale, fo.in_analysis_window,
       fo.review_score, fo.main_payment_type,
       COALESCE(p.category_en, 'unknown') AS category_en,
       s.seller_state, s.seller_city
FROM raw_order_items i
JOIN fact_orders fo       ON fo.order_id = i.order_id
LEFT JOIN dim_products p  ON p.product_id = i.product_id
LEFT JOIN dim_sellers s   ON s.seller_id = i.seller_id;

CREATE INDEX IF NOT EXISTS ix_foi_order  ON fact_order_items(order_id);
CREATE INDEX IF NOT EXISTS ix_fo_cust    ON fact_orders(customer_unique_id);

-- ---- 6. Analysis views (all business queries use these) ------------------
-- "Valid sale" = not canceled/unavailable; window = Jan-2017 .. Aug-2018
DROP VIEW IF EXISTS v_sales;
CREATE VIEW v_sales AS
SELECT * FROM fact_order_items WHERE is_valid_sale = 1 AND in_analysis_window = 1;

DROP VIEW IF EXISTS v_orders;
CREATE VIEW v_orders AS
SELECT * FROM fact_orders WHERE is_valid_sale = 1 AND in_analysis_window = 1 AND n_items IS NOT NULL;

DROP VIEW IF EXISTS v_delivered;
CREATE VIEW v_delivered AS
SELECT * FROM fact_orders
WHERE order_status = 'delivered' AND delivery_days IS NOT NULL
  AND in_analysis_window = 1 AND n_items IS NOT NULL;
