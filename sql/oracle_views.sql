CREATE OR REPLACE VIEW vw_monthly_financial_summary AS
SELECT
    d.month_year,
    SUM(CASE WHEN t.transaction_type = 'Income'
        THEN t.amount_inr ELSE 0 END) AS total_income,
    SUM(CASE WHEN t.transaction_type = 'Expense'
        THEN t.amount_inr ELSE 0 END) AS total_expense,
    SUM(CASE WHEN t.transaction_type = 'Income'
        THEN t.amount_inr ELSE -t.amount_inr END) AS net_savings
FROM fact_transactions t
JOIN dim_date d ON t.date_key = d.date_key
GROUP BY d.month_year;

CREATE OR REPLACE VIEW vw_category_expenses AS
SELECT
    c.category_name,
    COUNT(*) AS transaction_count,
    SUM(t.amount_inr) AS total_expense
FROM fact_transactions t
JOIN dim_category c ON t.category_id = c.category_id
WHERE t.transaction_type = 'Expense'
GROUP BY c.category_name;
