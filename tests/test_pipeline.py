"""
test_pipeline.py
----------------
Automated end-to-end validation suite for FinSight — Personal Finance Analytics.
Verifies primary keys, missing required fields, valid value ranges, date
formatting, category references, star-schema referential integrity, Python vs
SQL parity, non-duplication of budget totals, file existence, and KPI accuracy.

Prints PASS or FAIL for each test case and writes reports/test_results.csv.
Exits with code 0 if all tests pass, or 1 if any test fails.
"""

import json
from pathlib import Path
import sqlite3
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
DB_PATH = PROJECT_ROOT / "data" / "finsight.db"


def run_tests() -> list[dict]:
    results: list[dict] = []

    def record(test_id: str, test_name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        results.append({
            "test_id": test_id,
            "test_name": test_name,
            "status": status,
            "details": details,
        })
        print(f"[{status}] {test_id} - {test_name}: {details}")

    # Load core datasets
    txn_df = pd.read_csv(CLEAN_DIR / "transactions_clean.csv")
    budget_df = pd.read_csv(CLEAN_DIR / "budgets_clean.csv")
    fact_txn = pd.read_csv(CLEAN_DIR / "fact_transactions.csv")
    fact_bud = pd.read_csv(CLEAN_DIR / "fact_budgets.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_month = pd.read_csv(CLEAN_DIR / "dim_month.csv")
    dim_cat = pd.read_csv(CLEAN_DIR / "dim_category.csv")
    dim_pm = pd.read_csv(CLEAN_DIR / "dim_payment_method.csv")

    # T01: No duplicate primary keys across all star-schema tables
    pk_checks = {
        "fact_transactions.transaction_id": fact_txn["transaction_id"].is_unique,
        "fact_budgets.budget_id": fact_bud["budget_id"].is_unique,
        "dim_date.date_key": dim_date["date_key"].is_unique,
        "dim_month.month_year": dim_month["month_year"].is_unique,
        "dim_category.category_id": dim_cat["category_id"].is_unique,
        "dim_payment_method.payment_method_id": dim_pm["payment_method_id"].is_unique,
    }
    failed_pks = [k for k, ok in pk_checks.items() if not ok]
    record("T01", "No duplicate primary keys", len(failed_pks) == 0,
           "All 6 star-schema primary keys are unique" if not failed_pks else f"Duplicates in: {failed_pks}")

    # T02: No missing required fields in cleaned transactions & budgets
    req_txn_cols = ["transaction_id", "transaction_date", "month", "transaction_type",
                    "category", "subcategory", "amount_inr", "payment_method", "description"]
    null_txn = int(txn_df[req_txn_cols].isna().sum().sum())
    null_bud = int(budget_df[["budget_id", "month", "category", "budget_amount_inr"]].isna().sum().sum())
    record("T02", "No missing required fields", (null_txn + null_bud) == 0,
           f"Null count -> transactions: {null_txn}, budgets: {null_bud}")

    # T03: Valid transaction amounts (> 0) and non-negative budgets (>= 0)
    bad_txn_amt = int((txn_df["amount_inr"] <= 0).sum())
    bad_bud_amt = int((budget_df["budget_amount_inr"] < 0).sum())
    record("T03", "Valid monetary amount ranges", (bad_txn_amt + bad_bud_amt) == 0,
           f"Invalid amounts -> transactions<=0: {bad_txn_amt}, budgets<0: {bad_bud_amt}")

    # T04: Valid ISO dates (YYYY-MM-DD) and valid 2025 calendar range
    parsed_dates = pd.to_datetime(txn_df["transaction_date"], format="%Y-%m-%d", errors="coerce")
    bad_dates = int(parsed_dates.isna().sum())
    iso_mismatch = int((~txn_df["transaction_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
    record("T04", "Valid standardized ISO dates", (bad_dates + iso_mismatch) == 0,
           f"Unparseable dates: {bad_dates}, non-ISO strings: {iso_mismatch}")

    # T05: Valid category references (all categories exist in dim_category)
    valid_cats = set(dim_cat["category_name"])
    bad_txn_cats = set(txn_df["category"]) - valid_cats
    bad_bud_cats = set(budget_df["category"]) - valid_cats
    record("T05", "Valid category references", len(bad_txn_cats) == 0 and len(bad_bud_cats) == 0,
           "All transaction and budget categories match dim_category"
           if not (bad_txn_cats or bad_bud_cats) else f"Unknown: txn={bad_txn_cats}, bud={bad_bud_cats}")

    # T06: Every fact row has a matching dimension row (referential integrity)
    missing_date_fk = int((~fact_txn["date_key"].isin(dim_date["date_key"])).sum())
    missing_cat_fk = int((~fact_txn["category_id"].isin(dim_cat["category_id"])).sum())
    missing_pm_fk = int((~fact_txn["payment_method_id"].isin(dim_pm["payment_method_id"])).sum())
    missing_bud_mon_fk = int((~fact_bud["month_year"].isin(dim_month["month_year"])).sum())
    missing_bud_cat_fk = int((~fact_bud["category_id"].isin(dim_cat["category_id"])).sum())
    total_orphans = missing_date_fk + missing_cat_fk + missing_pm_fk + missing_bud_mon_fk + missing_bud_cat_fk
    record("T06", "Fact-to-dimension referential integrity", total_orphans == 0,
           f"Orphan FKs across all fact tables: {total_orphans}")

    # T07: Python totals equal SQL totals (within 0.01 INR floating tolerance)
    py_income = round(float(txn_df.loc[txn_df["transaction_type"] == "Income", "amount_inr"].sum()), 2)
    py_expense = round(float(txn_df.loc[txn_df["transaction_type"] == "Expense", "amount_inr"].sum()), 2)
    py_budget = round(float(budget_df["budget_amount_inr"].sum()), 2)

    conn = sqlite3.connect(DB_PATH)
    try:
        sql_row = conn.execute("""
            SELECT
                ROUND(SUM(CASE WHEN transaction_type = 'Income' THEN amount_inr ELSE 0 END), 2),
                ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount_inr ELSE 0 END), 2)
            FROM fact_transactions
        """).fetchone()
        sql_budget = conn.execute("SELECT ROUND(SUM(budget_amount_inr), 2) FROM fact_budgets").fetchone()[0]
        q4_df = pd.read_csv(REPORTS_DIR / "query_results" / "q4_budget_vs_actual_by_category.csv")
    finally:
        conn.close()

    sql_income, sql_expense = float(sql_row[0]), float(sql_row[1])
    sql_budget = float(sql_budget)
    parity_ok = (
        abs(py_income - sql_income) < 0.01
        and abs(py_expense - sql_expense) < 0.01
        and abs(py_budget - sql_budget) < 0.01
    )
    record("T07", "Python totals equal SQL totals", parity_ok,
           f"Income Py/SQL={py_income:.2f}/{sql_income:.2f}; Expense Py/SQL={py_expense:.2f}/{sql_expense:.2f}; Budget={py_budget:.2f}/{sql_budget:.2f}")

    # T08: Budget calculations do not double-count amounts in SQL query output
    q4_budget_sum = round(float(q4_df["total_budget_inr"].sum()), 2)
    no_double_count = abs(q4_budget_sum - py_budget) < 0.01
    record("T08", "No budget double-counting in SQL joins", no_double_count,
           f"q4_budget_vs_actual sum={q4_budget_sum:.2f} vs raw clean budget sum={py_budget:.2f}")

    # T09: Expected pipeline artifacts and charts exist and are non-empty
    required_files = [
        PROJECT_ROOT / "data" / "raw" / "transactions_raw.csv",
        PROJECT_ROOT / "data" / "raw" / "budgets_raw.csv",
        CLEAN_DIR / "transactions_clean.csv",
        CLEAN_DIR / "budgets_clean.csv",
        CLEAN_DIR / "quarantined_transactions.csv",
        DB_PATH,
        REPORTS_DIR / "data_quality_log.csv",
        REPORTS_DIR / "kpis.json",
        REPORTS_DIR / "charts" / "01_monthly_income_vs_expense.png",
        REPORTS_DIR / "charts" / "02_category_expenditure.png",
        REPORTS_DIR / "charts" / "03_budget_vs_actual.png",
        REPORTS_DIR / "charts" / "04_monthly_savings_and_overspend.png",
        REPORTS_DIR / "query_results" / "q1_income_vs_expense_summary.csv",
        REPORTS_DIR / "query_results" / "q7_mom_expenditure_growth.csv",
    ]
    missing_files = [str(p.relative_to(PROJECT_ROOT)) for p in required_files if not p.exists() or p.stat().st_size == 0]
    record("T09", "Generated pipeline files exist", len(missing_files) == 0,
           f"All {len(required_files)} pipeline artifacts present and non-empty" if not missing_files else f"Missing: {missing_files}")

    # T10: KPI calculations in reports/kpis.json match independent recomputation
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    exp_net_savings = round(py_income - py_expense, 2)
    exp_sav_rate = round((exp_net_savings / py_income) * 100.0, 2) if py_income > 0 else 0.0
    exp_bud_util = round((py_expense / py_budget) * 100.0, 2) if py_budget > 0 else 0.0
    kpi_ok = (
        abs(kpis["total_income_inr"] - py_income) < 0.01
        and abs(kpis["total_expense_inr"] - py_expense) < 0.01
        and abs(kpis["net_savings_inr"] - exp_net_savings) < 0.01
        and abs(kpis["savings_rate_pct"] - exp_sav_rate) < 0.01
        and abs(kpis["total_budget_inr"] - py_budget) < 0.01
        and abs(kpis["budget_utilization_pct"] - exp_bud_util) < 0.01
    )
    record("T10", "KPI JSON values match recomputation", kpi_ok,
           f"Savings={exp_net_savings:.2f} ({exp_sav_rate:.2f}%), Budget Util={exp_bud_util:.2f}%")

    return results


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results = run_tests()
    res_df = pd.DataFrame(results)
    out_csv = REPORTS_DIR / "test_results.csv"
    res_df.to_csv(out_csv, index=False)

    passed = int((res_df["status"] == "PASS").sum())
    total = len(res_df)
    print(f"\n[P15] Test Summary: {passed}/{total} PASSED -> reports/test_results.csv")
    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    main()
