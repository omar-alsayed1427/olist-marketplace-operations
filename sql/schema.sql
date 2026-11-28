-- =====================================================================
-- schema.sql  |  Olist Brazilian E-Commerce  |  SQLite
-- Raw landing tables (loaded 1:1 from data/raw/*.csv, no transformation)
-- Dates are kept as TEXT ('YYYY-MM-DD HH:MM:SS') exactly as delivered.
-- =====================================================================

DROP TABLE IF EXISTS raw_orders;
CREATE TABLE raw_orders (
    order_id                       TEXT PRIMARY KEY,
    customer_id                    TEXT NOT NULL,
    order_status                   TEXT,
    order_purchase_timestamp       TEXT,
    order_approved_at              TEXT,
    order_delivered_carrier_date   TEXT,
    order_delivered_customer_date  TEXT,
    order_estimated_delivery_date  TEXT
);

DROP TABLE IF EXISTS raw_order_items;
CREATE TABLE raw_order_items (
    order_id             TEXT NOT NULL,
    order_item_id        INTEGER NOT NULL,
    product_id           TEXT NOT NULL,
    seller_id            TEXT NOT NULL,
    shipping_limit_date  TEXT,
    price                REAL,
    freight_value        REAL,
    PRIMARY KEY (order_id, order_item_id)
);

DROP TABLE IF EXISTS raw_customers;
CREATE TABLE raw_customers (
    customer_id               TEXT PRIMARY KEY,   -- one per ORDER, not per person
    customer_unique_id        TEXT NOT NULL,      -- the real person
    customer_zip_code_prefix  INTEGER,
    customer_city             TEXT,
    customer_state            TEXT
);

DROP TABLE IF EXISTS raw_products;
CREATE TABLE raw_products (
    product_id                  TEXT PRIMARY KEY,
    product_category_name       TEXT,
    product_name_lenght         REAL,   -- (sic) misspelt in source
    product_description_lenght  REAL,   -- (sic) misspelt in source
    product_photos_qty          REAL,
    product_weight_g            REAL,
    product_length_cm           REAL,
    product_height_cm           REAL,
    product_width_cm            REAL
);

DROP TABLE IF EXISTS raw_payments;
CREATE TABLE raw_payments (
    order_id              TEXT NOT NULL,
    payment_sequential    INTEGER NOT NULL,
    payment_type          TEXT,
    payment_installments  INTEGER,
    payment_value         REAL,
    PRIMARY KEY (order_id, payment_sequential)
);

DROP TABLE IF EXISTS raw_reviews;
CREATE TABLE raw_reviews (          -- review_id is NOT unique in the source
    review_id                TEXT,
    order_id                 TEXT,
    review_score             INTEGER,
    review_comment_title     TEXT,
    review_comment_message   TEXT,
    review_creation_date     TEXT,
    review_answer_timestamp  TEXT
);

DROP TABLE IF EXISTS raw_sellers;
CREATE TABLE raw_sellers (
    seller_id                TEXT PRIMARY KEY,
    seller_zip_code_prefix   INTEGER,
    seller_city              TEXT,
    seller_state             TEXT
);

DROP TABLE IF EXISTS raw_category_translation;
CREATE TABLE raw_category_translation (
    product_category_name          TEXT PRIMARY KEY,
    product_category_name_english  TEXT
);

CREATE INDEX IF NOT EXISTS ix_raw_items_order   ON raw_order_items(order_id);
CREATE INDEX IF NOT EXISTS ix_raw_orders_cust   ON raw_orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_raw_reviews_order ON raw_reviews(order_id);
CREATE INDEX IF NOT EXISTS ix_raw_pay_order     ON raw_payments(order_id);
