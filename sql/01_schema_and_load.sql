-- ============================================================================
-- Phase 1: MySQL 8.0+ Schema for DataCo Global Supply Chain Analytics
-- ============================================================================
-- Normalized star/snowflake-style schema (4 tables):
--   1. customers   (1 row per customer_id)
--   2. products    (1 row per product_card_id)
--   3. orders      (1 row per order_id)
--   4. order_items (1 row per order_item_id)
--
-- How to load data:
--   Option A (Recommended): Run this script in MySQL Workbench, then execute:
--       python src/02_load_mysql.py --replace
--   Option B: Use LOAD DATA LOCAL INFILE from data/processed/*.csv.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS dataco_supply_chain
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE dataco_supply_chain;

-- Drop in reverse FK order for clean re-runs (comment out if keeping existing data)
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

-- 1. Customers
CREATE TABLE customers (
    customer_id       INT           NOT NULL,
    customer_fname    VARCHAR(100)  NULL,
    customer_lname    VARCHAR(100)  NULL,
    customer_segment  VARCHAR(50)   NOT NULL,
    customer_city     VARCHAR(100)  NULL,
    customer_state    VARCHAR(100)  NULL,
    customer_country  VARCHAR(100)  NULL,
    customer_street   VARCHAR(255)  NULL,
    customer_zipcode  VARCHAR(20)   NULL,
    PRIMARY KEY (customer_id),
    INDEX idx_customers_segment (customer_segment),
    INDEX idx_customers_country (customer_country)
) ENGINE=InnoDB;

-- 2. Products
CREATE TABLE products (
    product_card_id   INT            NOT NULL,
    product_name      VARCHAR(255)   NOT NULL,
    product_price     DECIMAL(12, 2) NOT NULL,
    product_status    TINYINT        NULL,
    category_id       INT            NOT NULL,
    category_name     VARCHAR(100)   NOT NULL,
    department_id     INT            NOT NULL,
    department_name   VARCHAR(100)   NOT NULL,
    PRIMARY KEY (product_card_id),
    INDEX idx_products_category (category_name),
    INDEX idx_products_department (department_name)
) ENGINE=InnoDB;

-- 3. Orders
CREATE TABLE orders (
    order_id                    INT            NOT NULL,
    customer_id                 INT            NOT NULL,
    order_date                  DATETIME       NOT NULL,
    shipping_date               DATETIME       NULL,
    order_year                  SMALLINT       NOT NULL,
    order_month                 CHAR(7)        NOT NULL,
    order_quarter               CHAR(7)        NOT NULL,
    order_status                VARCHAR(40)    NOT NULL,
    delivery_status             VARCHAR(40)    NOT NULL,
    shipping_mode               VARCHAR(40)    NOT NULL,
    days_for_shipping_real      TINYINT        NOT NULL,
    days_for_shipment_scheduled TINYINT        NOT NULL,
    delay_days                  SMALLINT       NOT NULL,
    order_to_ship_days          DECIMAL(10, 4) NULL,
    is_deliverable              TINYINT(1)     NOT NULL,
    is_late                     TINYINT(1)     NOT NULL,
    late_delivery_risk          TINYINT(1)     NOT NULL,
    market                      VARCHAR(50)    NOT NULL,
    order_region                VARCHAR(80)    NOT NULL,
    order_country               VARCHAR(100)   NOT NULL,
    order_state                 VARCHAR(100)   NULL,
    order_city                  VARCHAR(100)   NULL,
    latitude                    DECIMAL(10, 6) NULL,
    longitude                   DECIMAL(10, 6) NULL,
    payment_type                VARCHAR(30)    NULL,
    PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    INDEX idx_orders_month (order_month),
    INDEX idx_orders_status (order_status),
    INDEX idx_orders_delivery_status (delivery_status),
    INDEX idx_orders_shipping_mode (shipping_mode),
    INDEX idx_orders_market_region (market, order_region),
    INDEX idx_orders_deliverable_late (is_deliverable, is_late)
) ENGINE=InnoDB;

-- 4. Order Items (line-item grain)
CREATE TABLE order_items (
    order_item_id           INT            NOT NULL,
    order_id                INT            NOT NULL,
    product_card_id         INT            NOT NULL,
    order_item_product_price DECIMAL(12, 2) NOT NULL,
    order_item_quantity     SMALLINT       NOT NULL,
    gross_sales             DECIMAL(12, 2) NOT NULL,
    order_item_discount     DECIMAL(12, 2) NOT NULL,
    order_item_discount_rate DECIMAL(8, 4) NOT NULL,
    discount_band           VARCHAR(20)    NOT NULL,
    net_sales               DECIMAL(12, 2) NOT NULL,
    profit                  DECIMAL(12, 2) NOT NULL,
    order_item_profit_ratio DECIMAL(10, 4) NULL,
    profit_margin           DECIMAL(10, 4) NULL,
    is_unprofitable         TINYINT(1)     NOT NULL,
    PRIMARY KEY (order_item_id),
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_items_product
        FOREIGN KEY (product_card_id) REFERENCES products (product_card_id),
    INDEX idx_items_order (order_id),
    INDEX idx_items_product (product_card_id),
    INDEX idx_items_unprofitable (is_unprofitable),
    INDEX idx_items_discount_band (discount_band)
) ENGINE=InnoDB;

-- Post-load sanity check query:
-- SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
-- UNION ALL SELECT 'products', COUNT(*) FROM products
-- UNION ALL SELECT 'orders', COUNT(*) FROM orders
-- UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;
