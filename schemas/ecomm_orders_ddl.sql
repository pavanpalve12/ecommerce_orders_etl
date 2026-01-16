-- ============================================================================
-- Warehouse DDL (UPDATED)
-- Surrogate keys use AUTOINCREMENT to prevent ID reuse
-- Aligned with source data + T1/T2 design
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Customers Dimension
-- ---------------------------------------------------------------------------
CREATE TABLE customers_dim (
    customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    first_name TEXT,
    last_name TEXT,
    email TEXT,
    signup_date TEXT,

    -- T2 derived
    customer_full_name TEXT,
    email_domain TEXT,
    customer_tenure_days INTEGER,
    customer_tenure_bucket TEXT
);

-- ---------------------------------------------------------------------------
-- Products Dimension
-- ---------------------------------------------------------------------------
CREATE TABLE products_dim (
    product_key INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    product_name TEXT,
    category TEXT,
    unit_price REAL,

    -- T2 derived
    category_normalized TEXT,
    price_band TEXT,
    is_premium_product INTEGER
);

-- ---------------------------------------------------------------------------
-- Carrier Dimension
-- ---------------------------------------------------------------------------
CREATE TABLE carrier_dim (
    carrier_key INTEGER PRIMARY KEY AUTOINCREMENT,
    carrier_id INTEGER NOT NULL,
    carrier_name TEXT,

    -- T2 derived
    carrier_name_upper TEXT,
    carrier_type TEXT,
    sla_days INTEGER
);

-- ---------------------------------------------------------------------------
-- Return Reason Dimension
-- ---------------------------------------------------------------------------
CREATE TABLE return_reason_dim (
    return_reason_key INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    return_reason TEXT,

    -- T2 derived
    reason_category TEXT,
    is_customer_fault INTEGER
);

-- ---------------------------------------------------------------------------
-- Date Dimension
-- NOTE: date_key is deterministic (YYYYMMDD), not AUTOINCREMENT
-- ---------------------------------------------------------------------------
CREATE TABLE date_dim (
    date_key INTEGER PRIMARY KEY,
    date TEXT NOT NULL,

    -- T2 derived
    year INTEGER,
    month INTEGER,
    day INTEGER,
    day_of_week TEXT,
    is_weekend INTEGER
);

-- ---------------------------------------------------------------------------
-- Order Fulfillment Fact
-- ---------------------------------------------------------------------------
CREATE TABLE order_fulfillment_fact (
    fulfillment_key INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,

    -- Source columns
    order_ts TEXT,
    shipped_ts TEXT,
    delivered_ts TEXT,
    customer_id INTEGER,
    product_id INTEGER,
    qty INTEGER,
    unit_price REAL,

    -- Foreign keys (resolved during Load)
    order_date_key INTEGER,
    ship_date_key INTEGER,
    delivery_date_key INTEGER,
    customer_key INTEGER,
    product_key INTEGER,
    carrier_key INTEGER,
    return_reason_key INTEGER,

    -- T2 derived metrics
    gross_amount REAL,
    fulfillment_days INTEGER,
    is_delayed INTEGER,
    is_returned INTEGER
);
