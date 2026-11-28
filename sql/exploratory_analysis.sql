-- =====================================================================
-- exploratory_analysis.sql  |  BEGINNER level (Q01-Q08)
-- Scope for sales queries: v_sales / v_orders (valid orders, Jan-2017..Aug-2018)
-- Revenue = SUM(price)  (product value, excluding freight)
-- =====================================================================

-- @Q01 | BEGINNER | G. Operational Performance
-- Question: How many records does each cleaned table hold (data sanity check)?
-- Explanation: UNION ALL of COUNT(*) per table confirms nothing was lost or fanned-out during cleaning.
SELECT 'fact_orders' AS table_name, COUNT(*) AS row_count FROM fact_orders
UNION ALL SELECT 'fact_order_items', COUNT(*) FROM fact_order_items
UNION ALL SELECT 'dim_customers',    COUNT(*) FROM dim_customers
UNION ALL SELECT 'dim_products',     COUNT(*) FROM dim_products
UNION ALL SELECT 'dim_sellers',      COUNT(*) FROM dim_sellers
UNION ALL SELECT 'fact_reviews',     COUNT(*) FROM fact_reviews;

-- @Q02 | BEGINNER | G. Operational Performance
-- Question: What share of all orders ends in each order status?
-- Explanation: GROUP BY status; the percentage uses a scalar subquery for the grand total.
SELECT order_status,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_orders), 2) AS pct_of_orders
FROM fact_orders
GROUP BY order_status
ORDER BY orders DESC;

-- @Q03 | BEGINNER | A. Sales Performance
-- Question: What are the headline KPIs (revenue, freight, orders, items, customers, AOV)?
-- Explanation: Aggregate functions over the in-scope sales view. AOV = item revenue / orders.
SELECT ROUND(SUM(price), 2)                         AS total_revenue,
       ROUND(SUM(freight_value), 2)                 AS total_freight,
       COUNT(DISTINCT order_id)                     AS total_orders,
       COUNT(*)                                     AS items_sold,
       COUNT(DISTINCT customer_unique_id)           AS unique_customers,
       ROUND(SUM(price) / COUNT(DISTINCT order_id), 2) AS avg_order_value
FROM v_sales;

-- @Q04 | BEGINNER | F. Time Analysis
-- Question: How do revenue and orders evolve month by month?
-- Explanation: GROUP BY purchase month, ORDER BY chronologically.
SELECT purchase_month,
       COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(price), 2)     AS revenue
FROM v_sales
GROUP BY purchase_month
ORDER BY purchase_month;

-- @Q05 | BEGINNER | D. Product Analysis
-- Question: Which 10 product categories generate the most revenue?
-- Explanation: GROUP BY category, ORDER BY revenue DESC, LIMIT 10.
SELECT category_en,
       COUNT(*)             AS items_sold,
       ROUND(SUM(price), 2) AS revenue
FROM v_sales
GROUP BY category_en
ORDER BY revenue DESC
LIMIT 10;

-- @Q06 | BEGINNER | E. Geographic Analysis
-- Question: Which 10 customer states generate the most revenue?
-- Explanation: Group by customer_state; revenue share uses a subquery for the total.
SELECT customer_state,
       COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(price), 2)     AS revenue,
       ROUND(100.0 * SUM(price) / (SELECT SUM(price) FROM v_sales), 2) AS pct_of_revenue
FROM v_sales
GROUP BY customer_state
ORDER BY revenue DESC
LIMIT 10;

-- @Q07 | BEGINNER | B. Profitability (revenue quality)
-- Question: How do customers pay (payment-method mix by orders and value)?
-- Explanation: Uses each order's main payment method; WHERE excludes orders with no payment record.
SELECT main_payment_type,
       COUNT(*)                         AS orders,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM v_orders WHERE main_payment_type IS NOT NULL), 2) AS pct_orders,
       ROUND(AVG(payment_value), 2)     AS avg_payment_value
FROM v_orders
WHERE main_payment_type IS NOT NULL
GROUP BY main_payment_type
ORDER BY orders DESC;

-- @Q08 | BEGINNER | C. Customer Analysis
-- Question: How satisfied are customers (distribution of review scores)?
-- Explanation: Counts orders per score 1-5 and shows each score's share.
SELECT review_score,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM v_orders WHERE review_score IS NOT NULL), 2) AS pct
FROM v_orders
WHERE review_score IS NOT NULL
GROUP BY review_score
ORDER BY review_score DESC;
