PRAGMA foreign_keys = ON;

CREATE TABLE customers (
    customer_number TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    cvr TEXT NOT NULL UNIQUE,
    email_domain TEXT NOT NULL UNIQUE,
    default_address TEXT NOT NULL,
    payment_terms TEXT NOT NULL
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit TEXT NOT NULL,
    unit_price_dkk TEXT NOT NULL,
    pack_size INTEGER NOT NULL DEFAULT 1 CHECK (pack_size >= 1)
);

CREATE TABLE product_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_sku TEXT NOT NULL REFERENCES products(sku) ON DELETE CASCADE,
    alias TEXT NOT NULL,
    UNIQUE(product_sku, alias)
);

CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_customers_domain_lower ON customers(lower(email_domain));
CREATE INDEX idx_products_sku_upper ON products(upper(sku));
