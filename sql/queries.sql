-- ============================================================================
-- FinSight — Personal Finance Analytics
-- Analytical SQL Queries for SQLite (sql/queries.sql)
-- Each query is delimited by "-- QUERY: <output_name>" for automated export.
-- ============================================================================

-- QUERY: q1_income_vs_expense_summary
-- Question 1: What is the total income, total expenditure, net savings, and savings rate?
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
                * 100.0
                / SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END)
            )
        END,
        2
    ) AS savings_rate_pct,
    COUNT(*) AS total_transactions
FROM fact_transactions;

-- QUERY: q2_category_expenditure
-- Question 2: Which category has the highest expenditure and what is each category's share?
SELECT
    c.category_name,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(SUM(t.amount_inr), 2) AS total_spend_inr,
    ROUND(AVG(t.amount_inr), 2) AS avg_txn_inr,
    ROUND(MAX(t.amount_inr), 2) AS max_txn_inr,
    ROUND(SUM(t.amount_inr) * 100.0 / SUM(SUM(t.amount_inr)) OVER (), 2) AS spend_share_pct
FROM fact_transactions t
JOIN dim_category c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_id, c.category_name
ORDER BY total_spend_inr DESC;

-- QUERY: q3_monthly_spending_trend
-- Question 3: How do income and expenditure change month by month?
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

-- QUERY: q4_budget_vs_actual_by_category
-- Question 4: Which categories exceed their budgets? (Aggregates before joining to prevent budget double-counting)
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
    COALESCE(cb.total_budget_inr, 0) AS total_budget_inr,
    COALESCE(ca.actual_spend_inr, 0) AS actual_spend_inr,
    ROUND(COALESCE(cb.total_budget_inr, 0) - COALESCE(ca.actual_spend_inr, 0), 2) AS variance_inr,
    ROUND(
        CASE
            WHEN COALESCE(cb.total_budget_inr, 0) = 0 THEN 0
            ELSE (COALESCE(ca.actual_spend_inr, 0) * 100.0 / cb.total_budget_inr)
        END,
        2
    ) AS utilization_pct,
    CASE
        WHEN COALESCE(ca.actual_spend_inr, 0) > COALESCE(cb.total_budget_inr, 0) THEN 'Over Budget'
        WHEN COALESCE(ca.actual_spend_inr, 0) >= 0.85 * COALESCE(cb.total_budget_inr, 0) THEN 'Near Limit'
        ELSE 'Within Budget'
    END AS budget_status
FROM dim_category c
JOIN category_budget cb ON c.category_id = cb.category_id
LEFT JOIN category_actual ca ON c.category_id = ca.category_id
WHERE c.category_type = 'Expense'
ORDER BY utilization_pct DESC;

-- QUERY: q5_payment_method_distribution
-- Question 5: Which payment methods are most frequently used for expenses?
SELECT
    p.payment_method_name,
    COUNT(t.transaction_id) AS txn_count,
    ROUND(COUNT(t.transaction_id) * 100.0 / SUM(COUNT(t.transaction_id)) OVER (), 2) AS txn_share_pct,
    ROUND(SUM(t.amount_inr), 2) AS total_amount_inr,
    ROUND(AVG(t.amount_inr), 2) AS avg_amount_inr
FROM fact_transactions t
JOIN dim_payment_method p ON t.payment_method_id = p.payment_method_id
WHERE t.transaction_type = 'Expense'
GROUP BY p.payment_method_id, p.payment_method_name
ORDER BY txn_count DESC;

-- QUERY: q6_monthly_savings_trend
-- Question 6: What is the monthly savings trend and budget utilization by month?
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
    ROUND(COALESCE(mt.income_inr, 0), 2) AS income_inr,
    ROUND(COALESCE(mt.expense_inr, 0), 2) AS expense_inr,
    ROUND(COALESCE(mb.budget_inr, 0), 2) AS budget_inr,
    ROUND(COALESCE(mt.income_inr, 0) - COALESCE(mt.expense_inr, 0), 2) AS net_savings_inr,
    ROUND(
        CASE
            WHEN COALESCE(mt.income_inr, 0) = 0 THEN 0
            ELSE ((mt.income_inr - mt.expense_inr) * 100.0 / mt.income_inr)
        END,
        2
    ) AS savings_rate_pct,
    CASE
        WHEN COALESCE(mt.income_inr, 0) - COALESCE(mt.expense_inr, 0) >= 0 THEN 'Surplus'
        ELSE 'Deficit'
    END AS savings_status
FROM dim_month m
LEFT JOIN monthly_txn mt ON m.month_year = mt.month_year
LEFT JOIN monthly_budget mb ON m.month_year = mb.month_year
ORDER BY m.month_year;

-- QUERY: q7_mom_expenditure_growth
-- Question 7: How does monthly expenditure compare with the previous month (Window Function: LAG)?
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
                * 100.0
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

-- QUERY: q8_monthly_category_overspends
-- Question 8: Which specific month-category combinations exceeded their monthly budget?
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
    ROUND(COALESCE(a.actual_spend_inr, 0), 2) AS actual_spend_inr,
    ROUND(COALESCE(a.actual_spend_inr, 0) - b.budget_amount_inr, 2) AS overspend_inr,
    ROUND(COALESCE(a.actual_spend_inr, 0) * 100.0 / NULLIF(b.budget_amount_inr, 0), 2) AS utilization_pct
FROM fact_budgets b
JOIN dim_category c ON b.category_id = c.category_id
LEFT JOIN monthly_cat_actual a
    ON b.month_year = a.month_year AND b.category_id = a.category_id
WHERE COALESCE(a.actual_spend_inr, 0) > b.budget_amount_inr
ORDER BY overspend_inr DESC;
