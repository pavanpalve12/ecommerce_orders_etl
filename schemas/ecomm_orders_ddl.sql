CREATE TABLE customers_dim (
    customer_key INTEGER PRIMARY KEY,
    customer_name TEXT,
    email TEXT,
    city TEXT,
    state TEXT
);

CREATE TABLE products_dim (
    product_key INTEGER PRIMARY KEY,
    product_name TEXT,
    category TEXT,
    price REAL
);

CREATE TABLE stores_dim (
    store_key INTEGER PRIMARY KEY,
    store_name TEXT,
    city TEXT,
    state TEXT
);

CREATE TABLE date_dim (
    date_key INTEGER PRIMARY KEY,
    date TEXT,
    year INTEGER,
    month INTEGER,
    day INTEGER
);

CREATE TABLE sales_fact (
    sales_id INTEGER PRIMARY KEY,
    date_key INTEGER,
    customer_key INTEGER,
    product_key INTEGER,
    store_key INTEGER,
    quantity INTEGER,
    gross_amount REAL
);
