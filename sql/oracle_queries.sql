-- ============================================================================
-- FinSight — Personal Finance Analytics
-- Oracle-Compatible Analytical SQL Queries (sql/oracle_queries.sql)
-- ============================================================================
-- Key Syntax Differences from SQLite:
--   1. COALESCE() works in both, though NVL() is Oracle's native two-arg helper.
--   2. Integer division is not truncated in Oracle NUMBER arithmetic (100 vs 100.0).
--   3. GROUP BY must include all non-aggregated SELECT expressions strictly.
--   4. Calling the PL/SQL procedure: EXEC sp_budget_status_report(NULL);

-- Q1: Total Income, Expenditure, Net Savings, and Savings Rate
SELECT
    ROUND(SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END), 2) AS total_income_inr,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount_inr ELSE 0 END), 2) AS total_expense_inr,
    ROUND(
        SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END) -
        SUM(CASE WHEN transaction_type = 'Expense' THEN amount_inr ELSE 0 END),
        2
    ) AS net_savings_inr,
    ROUND(
        CASE
            WHEN SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END) = 0 THEN 0
            ELSE (
                (SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END) -
                 SUM(CASE WHEN transaction_type = 'Expense' THEN amount_inr ELSE 0 END))
                * 100
                / SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END)
            )
        END,
        2
    ) AS savings_rate_pct,
    COUNT(*) AS total_transactions
FROM fact_transactions;

-- Q2: Category-wise Expenditure Ranking and Share
SELECT
    c.category_name,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount_inr), 2) AS total_spend_inr,
    ROUND(AVG(t.amount_inr), 2) AS avg_txn_inr,
    ROUND(MAX(t.amount_inr), 2) AS max_txn_inr,
    ROUND(SUM(t.amount_inr) * 100 / SUM(SUM(t.amount_inr)) OVER (), 2) AS spend_share_pct
FROM fact_transactions t
JOIN dim_category c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_id, c.category_name
ORDER BY total_spend_inr DESC;

-- Q3: Monthly Income and Expenditure Trend
SELECT
    m.month_year,
    m.month_name,
    m.quarter,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount_inr ELSE 0 END), 2) AS monthly_income_inr,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Expense' THEN t.amount_inr ELSE 0 END), 2) AS monthly_expense_inr
FROM dim_month m
LEFT JOIN dim_date d ON m.month_year = d.month_year
LEFT JOIN fact_transactions t ON d.date_key = t.date_key
GROUP BY m.month_year, m.month_name, m.quarter
ORDER BY m.month_year;

-- Q4: Budget vs Actual Expenditure by Category (CTE avoids budget duplication)
WITH category_actual AS (
    SELECT
        t.category_id,
        ROUND(SUM(t.amount_inr), 2) AS actual_spend_inr
    FROM fact_transactions t
    WHERE t.transaction_type = 'Expense'
    GROUP BY t.category_id
),
category_budget AS (
    SELECT
        b.category_id,
        ROUND(SUM(b.budget_amount_inr), 2) AS total_budget_inr
    FROM fact_budgets b
    GROUP BY b.category_id
)
SELECT
    c.category_name,
    NVL(cb.total_budget_inr, 0) AS total_budget_inr,
    NVL(ca.actual_spend_inr, 0) AS actual_spend_inr,
    ROUND(NVL(cb.total_budget_inr, 0) - NVL(ca.actual_spend_inr, 0), 2) AS variance_inr,
    ROUND(
        CASE
            WHEN NVL(cb.total_budget_inr, 0) = 0 THEN 0
            ELSE (NVL(ca.actual_spend_inr, 0) * 100 / cb.total_budget_inr)
        END,
        2
    ) AS utilization_pct,
    CASE
        WHEN NVL(ca.actual_spend_inr, 0) > NVL(cb.total_budget_inr, 0) THEN 'Over Budget'
        WHEN NVL(ca.actual_spend_inr, 0) >= 0.85 * NVL(cb.total_budget_inr, 0) THEN 'Near Limit'
        ELSE 'Within Budget'
    END AS budget_status
FROM dim_category c
JOIN category_budget cb ON c.category_id = cb.category_id
LEFT JOIN category_actual ca ON c.category_id = ca.category_id
WHERE c.category_type = 'Expense'
ORDER BY utilization_pct DESC;

-- Q5: Payment Method Usage Distribution
SELECT
    p.payment_method_name,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(COUNT(t.transaction_id) * 100 / SUM(COUNT(t.transaction_id)) OVER (), 2) AS txn_share_pct,
    ROUND(SUM(t.amount_inr), 2) AS total_amount_inr,
    ROUND(AVG(t.amount_inr), 2) AS avg_amount_inr
FROM fact_transactions t
JOIN dim_payment_method p ON t.payment_method_id = p.payment_method_id
WHERE t.transaction_type = 'Expense'
GROUP BY p.payment_method_id, p.payment_method_name
ORDER BY txn_count DESC;

-- Q6: Monthly Savings Trend
WITH monthly_txn AS (
    SELECT
        d.month_year,
        SUM(CASE WHEN t.transaction_type = 'Income' THEN t.amount_inr ELSE 0 END) AS income_inr,
        SUM(CASE WHEN t.transaction_type = 'Expense' THEN t.amount_inr ELSE 0 END) AS expense_inr
    FROM fact_transactions t
    JOIN dim_date d ON t.date_key = d.date_key
    GROUP BY d.month_year
),
monthly_budget AS (
    SELECT
        month_year,
        SUM(budget_amount_inr) AS budget_inr
    FROM fact_budgets
    GROUP BY month_year
)
SELECT
    m.month_year,
    m.month_name,
    ROUND(NVL(mt.income_inr, 0), 2) AS income_inr,
    ROUND(NVL(mt.expense_inr, 0), 2) AS expense_inr,
    ROUND(NVL(mb.budget_inr, 0), 2) AS budget_inr,
    ROUND(NVL(mt.income_inr, 0) - NVL(mt.expense_inr, 0), 2) AS net_savings_inr,
    ROUND(
        CASE
            WHEN NVL(mt.income_inr, 0) = 0 THEN 0
            ELSE ((mt.income_inr - mt.expense_inr) * 100 / mt.income_inr)
        END,
        2
    ) AS savings_rate_pct,
    CASE
        WHEN NVL(mt.income_inr, 0) - NVL(mt.expense_inr, 0) >= 0 THEN 'Surplus'
        ELSE 'Deficit'
    END AS savings_status
FROM dim_month m
LEFT JOIN monthly_txn mt ON m.month_year = mt.month_year
LEFT JOIN monthly_budget mb ON m.month_year = mb.month_year
ORDER BY m.month_year;

-- Q7: Month-over-Month Expenditure Comparison using LAG()
WITH monthly_exp AS (
    SELECT
        d.month_year,
        m.month_name,
        ROUND(SUM(t.amount_inr), 2) AS current_expense_inr
    FROM fact_transactions t
    JOIN dim_date d ON t.date_key = d.date_key
    JOIN dim_month m ON d.month_year = m.month_year
    WHERE t.transaction_type = 'Expense'
    GROUP BY d.month_year, m.month_name
)
SELECT
    month_year,
    month_name,
    current_expense_inr,
    LAG(current_expense_inr) OVER (ORDER BY month_year) AS prev_month_expense_inr,
    ROUND(current_expense_inr - LAG(current_expense_inr) OVER (ORDER BY month_year), 2) AS mom_change_inr,
    ROUND(
        CASE
            WHEN LAG(current_expense_inr) OVER (ORDER BY month_year) IS NULL THEN NULL
            WHEN LAG(current_expense_inr) OVER (ORDER BY month_year) = 0 THEN NULL
            ELSE (
                (current_expense_inr - LAG(current_expense_inr) OVER (ORDER BY month_year))
                * 100
                / LAG(current_expense_inr) OVER (ORDER BY month_year)
            )
        END,
        2
    ) AS mom_change_pct,
    CASE
        WHEN LAG(current_expense_inr) OVER (ORDER BY month_year) IS NULL THEN 'Baseline'
        WHEN current_expense_inr > LAG(current_expense_inr) OVER (ORDER BY month_year) THEN 'Increased'
        WHEN current_expense_inr < LAG(current_expense_inr) OVER (ORDER BY month_year) THEN 'Decreased'
        ELSE 'Unchanged'
    END AS mom_direction
FROM monthly_exp
ORDER BY month_year;

-- Q8: Monthly Category Overspend Exceptions
WITH monthly_cat_actual AS (
    SELECT
        d.month_year,
        t.category_id,
        ROUND(SUM(t.amount_inr), 2) AS actual_spend_inr
    FROM fact_transactions t
    JOIN dim_date d ON t.date_key = d.date_key
    WHERE t.transaction_type = 'Expense'
    GROUP BY d.month_year, t.category_id
)
SELECT
    b.month_year,
    c.category_name,
    ROUND(b.budget_amount_inr, 2) AS budget_amount_inr,
    ROUND(NVL(a.actual_spend_inr, 0), 2) AS actual_spend_inr,
    ROUND(NVL(a.actual_spend_inr, 0) - b.budget_amount_inr, 2) AS overspend_inr,
    ROUND(NVL(a.actual_spend_inr, 0) * 100 / NULLIF(b.budget_amount_inr, 0), 2) AS utilization_pct
FROM fact_budgets b
JOIN dim_category c ON b.category_id = c.category_id
LEFT JOIN monthly_cat_actual a
    ON b.month_year = a.month_year AND b.category_id = a.category_id
WHERE NVL(a.actual_spend_inr, 0) > b.budget_amount_inr
ORDER BY overspend_inr DESC;

-- Q9: Execute PL/SQL Budget Status Report (Oracle SQL*Plus / SQL Developer)
-- SET SERVEROUTPUT ON;
-- EXEC sp_budget_status_report(NULL);
