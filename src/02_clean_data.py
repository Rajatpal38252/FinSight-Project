"""
02_clean_data.py
----------------
Reads raw synthetic personal finance CSV files from data/raw/, applies
explicit data-quality rules without silently dropping records, exports
cleaned star-schema CSV tables to data/clean/, quarantines invalid rows to
data/clean/quarantined_transactions.csv, and records an auditable log in
reports/data_quality_log.csv.
"""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"

CANONICAL_CATEGORIES = {
    "food & dining": ("Food & Dining", "Expense"),
    "transportation": ("Transportation", "Expense"),
    "shopping": ("Shopping", "Expense"),
    "education": ("Education", "Expense"),
    "entertainment": ("Entertainment", "Expense"),
    "utilities": ("Utilities", "Expense"),
    "healthcare": ("Healthcare", "Expense"),
    "miscellaneous": ("Miscellaneous", "Expense"),
    "salary & stipend": ("Salary & Stipend", "Income"),
    "freelance & bonus": ("Freelance & Bonus", "Income"),
    "cashback & rewards": ("Cashback & Rewards", "Income"),
}

CANONICAL_PAYMENT_METHODS = {
    "upi": "UPI",
    "debit card": "Debit Card",
    "credit card": "Credit Card",
    "net banking": "Net Banking",
    "cash": "Cash",
    "unknown": "Unknown",
}


def parse_mixed_date(val: object) -> object:
    """Parse ISO, DD-MM-YYYY, DD/MM/YYYY, or DD-Mon-YYYY dates safely."""
    if pd.isna(val):
        return pd.NaT
    text = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def clean_transactions(raw_txn: pd.DataFrame, log_entries: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean raw transactions, returning (valid_clean_df, quarantined_df)."""
    df = raw_txn.copy()

    # 1. Exact / primary-key duplicate removal
    dup_mask = df.duplicated(subset=["transaction_id"], keep="first")
    dup_count = int(dup_mask.sum())
    df = df[~dup_mask].copy()
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Duplicate transaction records",
        "rule_applied": "Deduplicated on transaction_id keeping first occurrence",
        "rows_affected": dup_count,
    })

    # 2. Standardize category casing and whitespace
    raw_cat = df["category"].astype(str)
    trimmed_lower_cat = raw_cat.str.strip().str.lower()
    mapped_cat = trimmed_lower_cat.map(lambda x: CANONICAL_CATEGORIES.get(x, (None, None))[0])
    cat_changed = int(((raw_cat != mapped_cat) & mapped_cat.notna()).sum())
    df["category"] = mapped_cat
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Inconsistent category text formatting",
        "rule_applied": "Trimmed whitespace and mapped to canonical Title Case category names",
        "rows_affected": cat_changed,
    })

    # 3. Missing and inconsistent payment_method
    missing_pm = int(df["payment_method"].isna().sum())
    df["payment_method"] = df["payment_method"].fillna("Unknown")
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Missing payment_method values",
        "rule_applied": "Imputed missing payment_method with 'Unknown' to preserve transaction",
        "rows_affected": missing_pm,
    })

    raw_pm = df["payment_method"].astype(str)
    std_pm = raw_pm.str.strip().str.lower().map(lambda x: CANONICAL_PAYMENT_METHODS.get(x, "Unknown"))
    pm_changed = int((raw_pm != std_pm).sum())
    df["payment_method"] = std_pm
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Inconsistent payment_method formatting",
        "rule_applied": "Normalized whitespace and casing to canonical payment method labels",
        "rows_affected": pm_changed,
    })

    # 4. Missing description
    missing_desc = int(df["description"].isna().sum())
    df["description"] = df["description"].fillna("No description provided").astype(str).str.strip()
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Missing transaction descriptions",
        "rule_applied": "Filled null description with 'No description provided'",
        "rows_affected": missing_desc,
    })

    # 5. Date parsing & standardization to ISO YYYY-MM-DD
    iso_pattern = df["transaction_date"].astype(str).str.strip().str.match(r"^\d{4}-\d{2}-\d{2}$")
    parsed_dates = df["transaction_date"].apply(parse_mixed_date)
    non_iso_valid = int((~iso_pattern & parsed_dates.notna()).sum())
    invalid_date_mask = parsed_dates.isna()
    df["parsed_date"] = parsed_dates
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Non-ISO date formats (DD-MM-YYYY, DD/MM/YYYY, DD-Mon-YYYY)",
        "rule_applied": "Parsed mixed date formats and standardized to ISO YYYY-MM-DD",
        "rows_affected": non_iso_valid,
    })

    # 6. Derive missing month from valid parsed_date
    missing_month_mask = df["month"].isna() & df["parsed_date"].notna()
    missing_month_count = int(missing_month_mask.sum())
    df.loc[df["parsed_date"].notna(), "month"] = df.loc[df["parsed_date"].notna(), "parsed_date"].dt.strftime("%Y-%m")
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Missing month field",
        "rule_applied": "Derived YYYY-MM month string from standardized transaction_date",
        "rows_affected": missing_month_count,
    })

    # 7. Validate amount_inr (> 0 and numeric) and category membership; quarantine invalid rows
    df["amount_num"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    invalid_amt_mask = df["amount_num"].isna() | (df["amount_num"] <= 0)
    invalid_cat_mask = df["category"].isna()

    quarantine_mask = invalid_date_mask | invalid_amt_mask | invalid_cat_mask
    quarantined = df[quarantine_mask].copy()

    reasons = []
    for idx in quarantined.index:
        r = []
        if invalid_date_mask.loc[idx]:
            r.append("Invalid or unparseable transaction_date")
        if df.loc[idx, "amount_num"] is pd.NA or pd.isna(df.loc[idx, "amount_num"]):
            r.append("Missing or non-numeric amount_inr")
        elif df.loc[idx, "amount_num"] <= 0:
            r.append("Non-positive amount_inr (<= 0)")
        if invalid_cat_mask.loc[idx]:
            r.append("Unknown category")
        reasons.append("; ".join(r))
    quarantined["quarantine_reason"] = reasons

    # Log specific quarantine counts transparently
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Invalid or unparseable transaction dates",
        "rule_applied": "Quarantined records with impossible/unparseable dates to quarantined_transactions.csv",
        "rows_affected": int(invalid_date_mask.sum()),
    })
    log_entries.append({
        "dataset": "transactions_raw.csv",
        "issue": "Missing or non-positive transaction amounts (<= 0)",
        "rule_applied": "Quarantined records with null, zero, or negative amounts to quarantined_transactions.csv",
        "rows_affected": int(invalid_amt_mask.sum()),
    })

    clean_df = df[~quarantine_mask].copy()
    clean_df["transaction_date"] = clean_df["parsed_date"].dt.strftime("%Y-%m-%d")
    clean_df["amount_inr"] = clean_df["amount_num"].round(2)
    clean_df["subcategory"] = clean_df["subcategory"].astype(str).str.strip()
    clean_df["transaction_type"] = clean_df["transaction_type"].astype(str).str.strip()

    keep_cols = [
        "transaction_id",
        "transaction_date",
        "month",
        "transaction_type",
        "category",
        "subcategory",
        "amount_inr",
        "payment_method",
        "description",
    ]
    clean_df = clean_df[keep_cols].sort_values(["transaction_date", "transaction_id"]).reset_index(drop=True)
    quarantined = quarantined.drop(columns=["parsed_date", "amount_num"], errors="ignore").reset_index(drop=True)

    return clean_df, quarantined


def clean_budgets(raw_budget: pd.DataFrame, log_entries: list[dict]) -> pd.DataFrame:
    """Clean raw monthly budget table."""
    df = raw_budget.copy()

    # Standardize category first so duplicate (month, category) pairs are caught cleanly
    raw_cat = df["category"].astype(str)
    std_cat = raw_cat.str.strip().str.lower().map(lambda x: CANONICAL_CATEGORIES.get(x, (None, None))[0])
    cat_changed = int(((raw_cat != std_cat) & std_cat.notna()).sum())
    df["category"] = std_cat
    log_entries.append({
        "dataset": "budgets_raw.csv",
        "issue": "Inconsistent budget category formatting",
        "rule_applied": "Trimmed whitespace and mapped to canonical category names",
        "rows_affected": cat_changed,
    })

    dup_mask = df.duplicated(subset=["month", "category"], keep="first")
    dup_count = int(dup_mask.sum())
    df = df[~dup_mask].copy()
    log_entries.append({
        "dataset": "budgets_raw.csv",
        "issue": "Duplicate monthly category budget rows",
        "rule_applied": "Deduplicated on (month, category) keeping first occurrence",
        "rows_affected": dup_count,
    })

    df["budget_amount_inr"] = pd.to_numeric(df["budget_amount_inr"], errors="coerce").round(2)
    df = df.sort_values(["month", "category"]).reset_index(drop=True)
    df["budget_id"] = range(1, len(df) + 1)
    return df[["budget_id", "month", "category", "budget_amount_inr"]]


def build_star_schema_tables(clean_txn: pd.DataFrame, clean_budget: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Derive conformed dimension and fact CSV tables for SQL & Power BI."""
    # dim_month (all 12 months in 2025)
    months = sorted(set(clean_txn["month"]).union(set(clean_budget["month"])))
    dim_month_rows = []
    for m in months:
        dt = pd.to_datetime(f"{m}-01")
        q = f"Q{((dt.month - 1) // 3) + 1}"
        dim_month_rows.append({
            "month_year": m,
            "year": dt.year,
            "month_num": dt.month,
            "month_name": dt.strftime("%b"),
            "quarter": q,
        })
    dim_month = pd.DataFrame(dim_month_rows)

    # dim_date (full calendar year 2025 so Power BI Date Table is continuous)
    all_dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": all_dates.strftime("%Y-%m-%d"),
        "month_year": all_dates.strftime("%Y-%m"),
        "year": all_dates.year,
        "quarter": ["Q" + str(((d.month - 1) // 3) + 1) for d in all_dates],
        "month_num": all_dates.month,
        "month_name": all_dates.strftime("%b"),
        "day_num": all_dates.day,
        "day_of_week": all_dates.strftime("%A"),
        "is_weekend": (all_dates.day_of_week >= 5).astype(int),
    })

    # dim_category
    cat_items = sorted(set(CANONICAL_CATEGORIES.values()), key=lambda x: (x[1], x[0]))
    dim_category = pd.DataFrame([
        {"category_id": idx + 1, "category_name": name, "category_type": ctype}
        for idx, (name, ctype) in enumerate(cat_items)
    ])
    cat_map = dict(zip(dim_category["category_name"], dim_category["category_id"]))

    # dim_payment_method
    pm_list = ["UPI", "Debit Card", "Credit Card", "Net Banking", "Cash", "Unknown"]
    dim_payment_method = pd.DataFrame([
        {"payment_method_id": idx + 1, "payment_method_name": pm}
        for idx, pm in enumerate(pm_list)
    ])
    pm_map = dict(zip(dim_payment_method["payment_method_name"], dim_payment_method["payment_method_id"]))

    # fact_transactions
    fact_transactions = pd.DataFrame({
        "transaction_id": clean_txn["transaction_id"],
        "date_key": clean_txn["transaction_date"],
        "category_id": clean_txn["category"].map(cat_map),
        "payment_method_id": clean_txn["payment_method"].map(pm_map),
        "transaction_type": clean_txn["transaction_type"],
        "subcategory": clean_txn["subcategory"],
        "amount_inr": clean_txn["amount_inr"],
        "description": clean_txn["description"],
    })

    # fact_budgets
    fact_budgets = pd.DataFrame({
        "budget_id": clean_budget["budget_id"],
        "month_year": clean_budget["month"],
        "category_id": clean_budget["category"].map(cat_map),
        "budget_amount_inr": clean_budget["budget_amount_inr"],
    })

    return {
        "dim_month": dim_month,
        "dim_date": dim_date,
        "dim_category": dim_category,
        "dim_payment_method": dim_payment_method,
        "fact_transactions": fact_transactions,
        "fact_budgets": fact_budgets,
    }


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_txn = pd.read_csv(RAW_DIR / "transactions_raw.csv")
    raw_budget = pd.read_csv(RAW_DIR / "budgets_raw.csv")

    log_entries: list[dict] = []
    clean_txn, quarantined_txn = clean_transactions(raw_txn, log_entries)
    clean_budget = clean_budgets(raw_budget, log_entries)

    # Export flat cleaned CSVs (human-friendly) + star-schema tables (SQL & Power BI)
    clean_txn.to_csv(CLEAN_DIR / "transactions_clean.csv", index=False)
    clean_budget.to_csv(CLEAN_DIR / "budgets_clean.csv", index=False)
    quarantined_txn.to_csv(CLEAN_DIR / "quarantined_transactions.csv", index=False)

    star_tables = build_star_schema_tables(clean_txn, clean_budget)
    for name, table_df in star_tables.items():
        table_df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)

    log_df = pd.DataFrame(log_entries)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print("[P6] Data cleaning completed:")
    print(f"     -> Raw transactions: {len(raw_txn)} | Valid clean: {len(clean_txn)} | Quarantined: {len(quarantined_txn)}")
    print(f"     -> Raw budgets:      {len(raw_budget)} | Valid clean: {len(clean_budget)}")
    print(f"     -> Quality log saved: reports/data_quality_log.csv ({len(log_df)} rules logged)")


if __name__ == "__main__":
    main()
