-- ============================================================================
-- FinSight — Personal Finance Analytics
-- Oracle SQL Star Schema DDL & PL/SQL Budget Status Procedure (sql/oracle_schema.sql)
-- ============================================================================
-- Key Differences from SQLite:
--   1. TEXT -> VARCHAR2(n); REAL -> NUMBER(12,2); INTEGER -> NUMBER(10)
--   2. DATE column stored as Oracle DATE type in dim_date
--   3. DROP TABLE IF EXISTS replaced with exception-safe PL/SQL block or DROP
--   4. NUMBER(1) used for boolean flag (is_weekend)
--   5. Includes a PL/SQL stored procedure (sp_budget_status_report) using
--      DBMS_OUTPUT.PUT_LINE for category-wise budget status reporting.

-- Optional cleanup (run if recreating tables in Oracle 12c+)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_TRANSACTIONS', 'FACT_BUDGETS',
            'DIM_DATE', 'DIM_MONTH', 'DIM_CATEGORY', 'DIM_PAYMENT_METHOD'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS';
    END LOOP;
END;
/

CREATE TABLE dim_month (
    month_year  VARCHAR2(7) PRIMARY KEY,
    year        NUMBER(4) NOT NULL CHECK (year BETWEEN 2020 AND 2035),
    month_num   NUMBER(2) NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name  VARCHAR2(15) NOT NULL,
    quarter     VARCHAR2(2) NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4'))
);

CREATE TABLE dim_date (
    date_key     DATE PRIMARY KEY,
    month_year   VARCHAR2(7) NOT NULL,
    year         NUMBER(4) NOT NULL CHECK (year BETWEEN 2020 AND 2035),
    quarter      VARCHAR2(2) NOT NULL CHECK (quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    month_num    NUMBER(2) NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   VARCHAR2(15) NOT NULL,
    day_num      NUMBER(2) NOT NULL CHECK (day_num BETWEEN 1 AND 31),
    day_of_week  VARCHAR2(12) NOT NULL,
    is_weekend   NUMBER(1) NOT NULL CHECK (is_weekend IN (0, 1)),
    CONSTRAINT fk_date_month FOREIGN KEY (month_year) REFERENCES dim_month(month_year)
);

CREATE TABLE dim_category (
    category_id    NUMBER(10) PRIMARY KEY,
    category_name  VARCHAR2(50) NOT NULL UNIQUE,
    category_type  VARCHAR2(10) NOT NULL CHECK (category_type IN ('Income', 'Expense'))
);

CREATE TABLE dim_payment_method (
    payment_method_id    NUMBER(10) PRIMARY KEY,
    payment_method_name  VARCHAR2(30) NOT NULL UNIQUE
);

CREATE TABLE fact_transactions (
    transaction_id     VARCHAR2(20) PRIMARY KEY,
    date_key           DATE NOT NULL,
    category_id        NUMBER(10) NOT NULL,
    payment_method_id  NUMBER(10) NOT NULL,
    transaction_type   VARCHAR2(10) NOT NULL CHECK (transaction_type IN ('Income', 'Expense')),
    subcategory        VARCHAR2(60) NOT NULL,
    amount_inr         NUMBER(12, 2) NOT NULL CHECK (amount_inr > 0),
    description        VARCHAR2(200) NOT NULL,
    CONSTRAINT fk_txn_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    CONSTRAINT fk_txn_cat  FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    CONSTRAINT fk_txn_pm   FOREIGN KEY (payment_method_id) REFERENCES dim_payment_method(payment_method_id)
);

CREATE TABLE fact_budgets (
    budget_id          NUMBER(10) PRIMARY KEY,
    month_year         VARCHAR2(7) NOT NULL,
    category_id        NUMBER(10) NOT NULL,
    budget_amount_inr  NUMBER(12, 2) NOT NULL CHECK (budget_amount_inr >= 0),
    CONSTRAINT fk_bud_month FOREIGN KEY (month_year) REFERENCES dim_month(month_year),
    CONSTRAINT fk_bud_cat   FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    CONSTRAINT uq_bud_month_cat UNIQUE (month_year, category_id)
);

CREATE INDEX idx_fact_txn_date ON fact_transactions(date_key);
CREATE INDEX idx_fact_txn_cat  ON fact_transactions(category_id);
CREATE INDEX idx_fact_txn_pm   ON fact_transactions(payment_method_id);
CREATE INDEX idx_fact_bud_mon  ON fact_budgets(month_year);

-- ============================================================================
-- PL/SQL Stored Procedure: Monthly / Overall Category Budget Status Report
-- Usage:
--   SET SERVEROUTPUT ON;
--   EXEC sp_budget_status_report('2025-12');  -- specific month
--   EXEC sp_budget_status_report(NULL);       -- full year summary
-- ============================================================================
CREATE OR REPLACE PROCEDURE sp_budget_status_report (
    p_month_year IN VARCHAR2 DEFAULT NULL
) AS
    CURSOR c_budget_status IS
        WITH actual_spend AS (
            SELECT
                d.month_year,
                t.category_id,
                SUM(t.amount_inr) AS actual_inr
            FROM fact_transactions t
            JOIN dim_date d ON t.date_key = d.date_key
            WHERE t.transaction_type = 'Expense'
              AND (p_month_year IS NULL OR d.month_year = p_month_year)
            GROUP BY d.month_year, t.category_id
        ),
        budget_agg AS (
            SELECT
                b.category_id,
                SUM(b.budget_amount_inr) AS total_budget_inr
            FROM fact_budgets b
            WHERE (p_month_year IS NULL OR b.month_year = p_month_year)
            GROUP BY b.category_id
        ),
        actual_agg AS (
            SELECT
                a.category_id,
                SUM(a.actual_inr) AS total_actual_inr
            FROM actual_spend a
            GROUP BY a.category_id
        )
        SELECT
            c.category_name,
            NVL(ba.total_budget_inr, 0) AS budget_inr,
            NVL(aa.total_actual_inr, 0) AS actual_inr,
            CASE
                WHEN NVL(ba.total_budget_inr, 0) = 0 THEN 0
                ELSE ROUND((NVL(aa.total_actual_inr, 0) / ba.total_budget_inr) * 100, 2)
            END AS utilization_pct,
            CASE
                WHEN NVL(aa.total_actual_inr, 0) > NVL(ba.total_budget_inr, 0) THEN 'OVER BUDGET'
                WHEN NVL(aa.total_actual_inr, 0) >= 0.85 * NVL(ba.total_budget_inr, 0) THEN 'NEAR LIMIT'
                ELSE 'UNDER BUDGET'
            END AS budget_status
        FROM dim_category c
        JOIN budget_agg ba ON c.category_id = ba.category_id
        LEFT JOIN actual_agg aa ON c.category_id = aa.category_id
        WHERE c.category_type = 'Expense'
        ORDER BY utilization_pct DESC;
BEGIN
    DBMS_OUTPUT.PUT_LINE('====================================================================');
    DBMS_OUTPUT.PUT_LINE('FinSight Budget Status Report | Scope: ' || NVL(p_month_year, 'ALL MONTHS (2025)'));
    DBMS_OUTPUT.PUT_LINE('====================================================================');
    DBMS_OUTPUT.PUT_LINE(
        RPAD('Category', 18) ||
        LPAD('Budget(INR)', 14) ||
        LPAD('Actual(INR)', 14) ||
        LPAD('Util(%)', 10) ||
        '  Status'
    );
    DBMS_OUTPUT.PUT_LINE('--------------------------------------------------------------------');

    FOR rec IN c_budget_status LOOP
        DBMS_OUTPUT.PUT_LINE(
            RPAD(rec.category_name, 18) ||
            LPAD(TO_CHAR(rec.budget_inr, '999,990.00'), 14) ||
            LPAD(TO_CHAR(rec.actual_inr, '999,990.00'), 14) ||
            LPAD(TO_CHAR(rec.utilization_pct, '990.00'), 10) ||
            '  ' || rec.budget_status
        );
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('====================================================================');
END sp_budget_status_report;
/
