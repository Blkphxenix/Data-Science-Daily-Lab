-- ============================================================================
-- Relational Schema DDL: B2B Wholesale Supply Chain & RFM Analytics
-- Compatible with MySQL 8.0+, PostgreSQL 14+, and SQLite 3.35+
-- ============================================================================

DROP TABLE IF EXISTS fact_wholesale_orders;
DROP TABLE IF EXISTS dim_accounts;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_warehouses;

CREATE TABLE dim_warehouses (
    warehouse_id    VARCHAR(10)  PRIMARY KEY,
    warehouse_name  VARCHAR(60)  NOT NULL,
    region          VARCHAR(20)  NOT NULL,
    capacity_units  INT          NOT NULL CHECK (capacity_units > 0)
);

CREATE TABLE dim_products (
    sku_id               VARCHAR(12)    PRIMARY KEY,
    sku_name             VARCHAR(100)   NOT NULL,
    category             VARCHAR(40)    NOT NULL,
    unit_cost            DECIMAL(10, 2) NOT NULL CHECK (unit_cost >= 0),
    unit_price           DECIMAL(10, 2) NOT NULL CHECK (unit_price >= unit_cost),
    reorder_point_units  INT            NOT NULL CHECK (reorder_point_units > 0),
    safety_stock_units   INT            NOT NULL CHECK (safety_stock_units >= 0)
);

CREATE TABLE dim_accounts (
    account_id    VARCHAR(10)  PRIMARY KEY,
    account_name  VARCHAR(100) NOT NULL,
    segment_tier  VARCHAR(20)  NOT NULL CHECK (segment_tier IN ('Enterprise', 'MidMarket', 'SMB')),
    industry      VARCHAR(40)  NOT NULL,
    region        VARCHAR(20)  NOT NULL,
    cohort_month  CHAR(7)      NOT NULL
);

CREATE TABLE fact_wholesale_orders (
    order_id          VARCHAR(12)    PRIMARY KEY,
    order_date        DATE           NOT NULL,
    account_id        VARCHAR(10)    NOT NULL,
    warehouse_id      VARCHAR(10)    NOT NULL,
    sku_id            VARCHAR(12)    NOT NULL,
    units_ordered     INT            NOT NULL CHECK (units_ordered > 0),
    units_shipped     INT            NOT NULL CHECK (units_shipped >= 0 AND units_shipped <= units_ordered),
    backorder_units   INT            NOT NULL CHECK (backorder_units >= 0),
    unit_price        DECIMAL(10, 2) NOT NULL,
    unit_cost         DECIMAL(10, 2) NOT NULL,
    gross_revenue     DECIMAL(12, 2) NOT NULL,
    net_revenue       DECIMAL(12, 2) NOT NULL,
    cogs              DECIMAL(12, 2) NOT NULL,
    gross_margin      DECIMAL(12, 2) NOT NULL,
    lead_time_days    DECIMAL(5, 1)  NOT NULL CHECK (lead_time_days > 0),
    on_time_delivery  BOOLEAN        NOT NULL,
    stockout_flag     BOOLEAN        NOT NULL,
    order_status      VARCHAR(20)    NOT NULL CHECK (order_status IN ('Fulfilled', 'Partial_Fill', 'Backordered')),
    FOREIGN KEY (account_id)   REFERENCES dim_accounts(account_id),
    FOREIGN KEY (warehouse_id) REFERENCES dim_warehouses(warehouse_id),
    FOREIGN KEY (sku_id)       REFERENCES dim_products(sku_id)
);

CREATE INDEX idx_orders_date_wh       ON fact_wholesale_orders (order_date, warehouse_id);
CREATE INDEX idx_orders_account_date  ON fact_wholesale_orders (account_id, order_date);
CREATE INDEX idx_orders_sku_stockout  ON fact_wholesale_orders (sku_id, stockout_flag);
