-- ============================================================================
-- FinSight — Personal Finance Analytics
-- SQLite Star Schema DDL (sql/schema.sql)
-- ============================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_budgets;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_month;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_payment_method;

-- Dimension: Month (grain: 1 row per YYYY-MM)
-- Allows fact_budgets (monthly grain) and dim_date (daily grain) to share
-- a conformed time hierarchy without fan-out or double-counting budgets.
CREATE TABLE dim_month (
    month_year  TEXT PRIMARY KEY,              -- Format: YYYY-MM
    year        INTEGER NOT NULL CHECK (year BETWEEN 2020 AND 2035),
    month_num   INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name  TEXT NOT NULL,
    quarter     TEXT NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4'))
);

-- Dimension: Date (grain: 1 row per calendar day)
CREATE TABLE dim_date (
    date_key     TEXT PRIMARY KEY,             -- Format: YYYY-MM-DD
    month_year   TEXT NOT NULL,
    year         INTEGER NOT NULL CHECK (year BETWEEN 2020 AND 2035),
    quarter      TEXT NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month_num    INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   TEXT NOT NULL,
    day_num      INTEGER NOT NULL CHECK (day_num BETWEEN 1 AND 31),
    day_of_week  TEXT NOT NULL,
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    FOREIGN KEY (month_year) REFERENCES dim_month(month_year)
);

-- Dimension: Category (grain: 1 row per Category)
CREATE TABLE dim_category (
    category_id    INTEGER PRIMARY KEY,
    category_name  TEXT NOT NULL UNIQUE,
    category_type  TEXT NOT NULL CHECK (category_type IN ('Income', 'Expense'))
);

-- Dimension: Payment Method (grain: 1 row per Payment Method)
CREATE TABLE dim_payment_method (
    payment_method_id    INTEGER PRIMARY KEY,
    payment_method_name  TEXT NOT NULL UNIQUE
);

-- Fact Table: Transactions (grain: 1 row per financial transaction)
CREATE TABLE fact_transactions (
    transaction_id     TEXT PRIMARY KEY,
    date_key           TEXT NOT NULL,
    category_id        INTEGER NOT NULL,
    payment_method_id  INTEGER NOT NULL,
    transaction_type   TEXT NOT NULL CHECK (transaction_type IN ('Income', 'Expense')),
    subcategory        TEXT NOT NULL,
    amount_inr         REAL NOT NULL CHECK (amount_inr > 0),
    description        TEXT NOT NULL,
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    FOREIGN KEY (payment_method_id) REFERENCES dim_payment_method(payment_method_id)
);

-- Fact Table: Monthly Category Budgets (grain: 1 row per month_year + category_id)
CREATE TABLE fact_budgets (
    budget_id          INTEGER PRIMARY KEY,
    month_year         TEXT NOT NULL,
    category_id        INTEGER NOT NULL,
    budget_amount_inr  REAL NOT NULL CHECK (budget_amount_inr >= 0),
    FOREIGN KEY (month_year) REFERENCES dim_month(month_year),
    FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    UNIQUE (month_year, category_id)
);

-- Helpful Indexes for Analytics Queries
CREATE INDEX idx_fact_txn_date ON fact_transactions(date_key);
CREATE INDEX idx_fact_txn_cat ON fact_transactions(category_id);
CREATE INDEX idx_fact_txn_pm ON fact_transactions(payment_method_id);
CREATE INDEX idx_fact_budget_month ON fact_budgets(month_year);
