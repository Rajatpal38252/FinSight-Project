"""
01_generate_data.py
-------------------
Generates a realistic synthetic personal finance dataset (FinSight) covering
12 months (Jan 2025 - Dec 2025) in Indian Rupees (INR), using a fixed random seed
for full reproducibility.

Outputs (relative to project root):
    - data/raw/transactions_raw.csv
    - data/raw/budgets_raw.csv

Note: All records are 100% synthetic. Controlled data-quality issues
(duplicates, inconsistent text casing/spacing, mixed date formats, missing
fields, and invalid amounts/dates) are intentionally injected so that
src/02_clean_data.py can detect, clean, quarantine, and audit them.
"""

from pathlib import Path
import random
import numpy as np
import pandas as pd

RANDOM_SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

EXPENSE_CATALOG = {
    "Food & Dining": {
        "monthly_budget": 10500.0,
        "subcategories": {
            "Groceries": (320, 1400, 0.30),
            "Food Delivery": (180, 680, 0.34),
            "Restaurants": (280, 1250, 0.20),
            "Coffee & Snacks": (60, 250, 0.16),
        },
        "weight": 0.35,
    },
    "Transportation": {
        "monthly_budget": 5200.0,
        "subcategories": {
            "Metro & Bus": (40, 220, 0.38),
            "Cab & Auto": (110, 520, 0.34),
            "Fuel": (350, 1300, 0.20),
            "Vehicle Maintenance": (300, 1100, 0.08),
        },
        "weight": 0.17,
    },
    "Shopping": {
        "monthly_budget": 5800.0,
        "subcategories": {
            "Clothing": (550, 2400, 0.35),
            "Personal Care": (160, 750, 0.30),
            "Electronics": (450, 3200, 0.15),
            "Home Essentials": (220, 1100, 0.20),
        },
        "weight": 0.12,
    },
    "Education": {
        "monthly_budget": 4200.0,
        "subcategories": {
            "Books & Supplies": (180, 950, 0.35),
            "Online Subscriptions": (299, 899, 0.35),
            "Course Fees": (750, 2100, 0.15),
            "Exam & Workshop": (250, 1200, 0.15),
        },
        "weight": 0.08,
    },
    "Entertainment": {
        "monthly_budget": 3200.0,
        "subcategories": {
            "Movies & Events": (220, 850, 0.30),
            "Streaming Apps": (149, 599, 0.25),
            "Weekend Outings": (320, 1200, 0.30),
            "Gaming & Hobbies": (180, 800, 0.15),
        },
        "weight": 0.10,
    },
    "Utilities": {
        "monthly_budget": 9500.0,
        "subcategories": {
            "Rent & Maintenance": (5500, 6200, 0.25),
            "Electricity": (600, 1650, 0.25),
            "Internet & Mobile": (399, 899, 0.30),
            "Water & Gas": (220, 650, 0.20),
        },
        "weight": 0.07,
    },
    "Healthcare": {
        "monthly_budget": 2800.0,
        "subcategories": {
            "Pharmacy": (120, 750, 0.45),
            "Doctor Consultation": (350, 900, 0.20),
            "Diagnostics": (450, 1400, 0.15),
            "Fitness & Wellness": (350, 1000, 0.20),
        },
        "weight": 0.06,
    },
    "Miscellaneous": {
        "monthly_budget": 2500.0,
        "subcategories": {
            "Gifts & Donations": (220, 1000, 0.35),
            "Travel & Misc": (180, 900, 0.30),
            "Bank Charges": (50, 300, 0.15),
            "Emergency Misc": (180, 850, 0.20),
        },
        "weight": 0.05,
    },
}

PAYMENT_METHODS = ["UPI", "Debit Card", "Credit Card", "Net Banking", "Cash"]
EXPENSE_PM_WEIGHTS = [0.54, 0.16, 0.14, 0.08, 0.08]

DESCRIPTIONS = {
    "Groceries": ["Local supermarket groceries", "Fresh vegetables and dairy", "Monthly pantry restock"],
    "Food Delivery": ["Swiggy dinner order", "Zomato lunch delivery", "Late night snack order"],
    "Restaurants": ["Dinner with friends", "Campus canteen & cafe", "Weekend family meal"],
    "Coffee & Snacks": ["Evening tea and snacks", "Cafe coffee break", "Bakery snacks"],
    "Metro & Bus": ["Metro smart card recharge", "Daily college bus pass", "City metro commute"],
    "Cab & Auto": ["Auto rickshaw commute", "Uber ride to station", "Ola cab booking"],
    "Fuel": ["Two-wheeler petrol refill", "Fuel station top-up"],
    "Vehicle Maintenance": ["Bike servicing and oil change", "Tire puncture repair"],
    "Clothing": ["Casual apparel purchase", "Seasonal footwear shopping", "College formal wear"],
    "Personal Care": ["Toiletries and grooming", "Skincare essentials", "Haircut and salon"],
    "Electronics": ["USB-C accessories & cables", "Earphones replacement", "Computer mouse & pad"],
    "Home Essentials": ["Hostel room organizer", "Kitchen utensils & storage", "Bedding purchase"],
    "Books & Supplies": ["Data analytics textbook", "Notebooks and stationery", "Lab printouts & binding"],
    "Online Subscriptions": ["Cloud & learning subscription", "Coding platform monthly plan", "E-book pass"],
    "Course Fees": ["Certification module fee", "Technical workshop registration"],
    "Exam & Workshop": ["Hackathon entry fee", "College seminar pass"],
    "Movies & Events": ["Weekend movie ticket", "College fest concert pass"],
    "Streaming Apps": ["OTT monthly subscription", "Music streaming plan"],
    "Weekend Outings": ["Friends bowling & cafe", "Day trip outing expenses"],
    "Gaming & Hobbies": ["Indoor sports & gaming", "Hobby art supplies"],
    "Rent & Maintenance": ["Monthly PG / flat rent", "Monthly room maintenance"],
    "Electricity": ["Monthly electricity bill", "Prepaid meter recharge"],
    "Internet & Mobile": ["Fiber broadband bill", "Mobile 5G prepaid recharge"],
    "Water & Gas": ["Cooking gas cylinder refill", "Monthly water utility"],
    "Pharmacy": ["Medicines and vitamins", "First-aid pharmacy purchase"],
    "Doctor Consultation": ["General physician visit", "Dental checkup consultation"],
    "Diagnostics": ["Annual blood test panel", "Routine health checkup"],
    "Fitness & Wellness": ["Gym monthly membership", "Yoga mat & wellness"],
    "Gifts & Donations": ["Birthday gift for friend", "Festival family gift"],
    "Travel & Misc": ["Outstation train ticket", "Courier and parcel charges"],
    "Bank Charges": ["ATM & SMS alert fee", "Annual card maintenance fee"],
    "Emergency Misc": ["Urgent document attestation", "Unplanned repair expense"],
}


def generate_transactions(rng: np.random.Generator) -> pd.DataFrame:
    """Generate 12 months of realistic synthetic income and expense transactions."""
    rows = []
    txn_counter = 1

    categories = list(EXPENSE_CATALOG.keys())
    cat_weights = np.array([EXPENSE_CATALOG[c]["weight"] for c in categories])
    cat_weights = cat_weights / cat_weights.sum()

    for month_num in range(1, 13):
        month_str = f"2025-{month_num:02d}"
        days_in_month = pd.Period(month_str, freq="M").days_in_month

        # 1. Fixed monthly income: Stipend / Salary (on day 1-5)
        salary_day = int(rng.integers(1, 6))
        salary_amt = float(np.round(rng.uniform(36000, 41500), 2))
        rows.append({
            "transaction_id": f"TXN{txn_counter:04d}",
            "transaction_date": f"{month_str}-{salary_day:02d}",
            "transaction_type": "Income",
            "category": "Salary & Stipend",
            "subcategory": "Monthly Stipend",
            "amount_inr": salary_amt,
            "payment_method": "Net Banking",
            "description": "Monthly internship stipend / allowance",
            "month": month_str,
        })
        txn_counter += 1

        # 2. Freelance / Part-time income (1 to 2 times per month)
        n_freelance = int(rng.choice([1, 2], p=[0.55, 0.45]))
        for _ in range(n_freelance):
            day = int(rng.integers(8, days_in_month + 1))
            amt = float(np.round(rng.uniform(3500, 9500), 2))
            rows.append({
                "transaction_id": f"TXN{txn_counter:04d}",
                "transaction_date": f"{month_str}-{day:02d}",
                "transaction_type": "Income",
                "category": "Freelance & Bonus",
                "subcategory": "Data & Tutoring Gig",
                "amount_inr": amt,
                "payment_method": str(rng.choice(["Net Banking", "UPI"], p=[0.6, 0.4])),
                "description": "Freelance analytics / peer tutoring payout",
                "month": month_str,
            })
            txn_counter += 1

        # 3. Occasional cashback / scholarship credit
        if rng.random() < 0.50:
            day = int(rng.integers(5, days_in_month + 1))
            amt = float(np.round(rng.uniform(350, 2200), 2))
            rows.append({
                "transaction_id": f"TXN{txn_counter:04d}",
                "transaction_date": f"{month_str}-{day:02d}",
                "transaction_type": "Income",
                "category": "Cashback & Rewards",
                "subcategory": "UPI Cashback & Merit",
                "amount_inr": amt,
                "payment_method": "UPI",
                "description": "Cashback / merit reward credit",
                "month": month_str,
            })
            txn_counter += 1

        # 4. Fixed monthly Rent & Maintenance + Broadband + Streaming
        rows.append({
            "transaction_id": f"TXN{txn_counter:04d}",
            "transaction_date": f"{month_str}-{int(rng.integers(2, 6)):02d}",
            "transaction_type": "Expense",
            "category": "Utilities",
            "subcategory": "Rent & Maintenance",
            "amount_inr": float(np.round(rng.uniform(5800, 6400), 2)),
            "payment_method": "UPI",
            "description": "Monthly PG / flat rent",
            "month": month_str,
        })
        txn_counter += 1

        # 5. Variable daily expenses (46-54 per month; festive bump in Oct/Nov)
        base_n = int(rng.integers(46, 55))
        if month_num in (10, 11):
            base_n += 10  # Festive season spending spike

        for _ in range(base_n):
            # Slight overspend factor in Food & Dining and Entertainment
            cat = str(rng.choice(categories, p=cat_weights))
            sub_dict = EXPENSE_CATALOG[cat]["subcategories"]
            sub_names = list(sub_dict.keys())
            sub_probs = np.array([sub_dict[s][2] for s in sub_names])
            sub_probs = sub_probs / sub_probs.sum()
            sub = str(rng.choice(sub_names, p=sub_probs))

            low, high, _ = sub_dict[sub]
            # Avoid duplicating Rent & Maintenance too often
            if sub == "Rent & Maintenance":
                sub = "Electricity"
                low, high, _ = sub_dict[sub]

            # Add realistic festive/summer spikes
            multiplier = 1.0
            if month_num in (10, 11) and cat in ("Shopping", "Food & Dining", "Entertainment"):
                multiplier = 1.32
            elif month_num in (5, 6) and cat == "Utilities":
                multiplier = 1.25  # Summer AC electricity bills

            amt = float(np.round(rng.uniform(low, high) * multiplier, 2))
            day = int(rng.integers(1, days_in_month + 1))
            pm = str(rng.choice(PAYMENT_METHODS, p=EXPENSE_PM_WEIGHTS))
            desc = str(rng.choice(DESCRIPTIONS[sub]))

            rows.append({
                "transaction_id": f"TXN{txn_counter:04d}",
                "transaction_date": f"{month_str}-{day:02d}",
                "transaction_type": "Expense",
                "category": cat,
                "subcategory": sub,
                "amount_inr": amt,
                "payment_method": pm,
                "description": desc,
                "month": month_str,
            })
            txn_counter += 1

    df = pd.DataFrame(rows)
    return df


def generate_budgets() -> pd.DataFrame:
    """Generate monthly category-wise budgets for all 12 months (96 base rows)."""
    rows = []
    budget_id = 1
    for month_num in range(1, 13):
        month_str = f"2025-{month_num:02d}"
        for cat, cfg in EXPENSE_CATALOG.items():
            rows.append({
                "budget_id": budget_id,
                "month": month_str,
                "category": cat,
                "budget_amount_inr": cfg["monthly_budget"],
            })
            budget_id += 1
    return pd.DataFrame(rows)


def inject_dirty_data(
    txn_df: pd.DataFrame, budget_df: pd.DataFrame, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Deliberately inject controlled data-quality issues into raw datasets
    for demonstration and verification of the cleaning pipeline.
    """
    dirty_txn = txn_df.copy()
    n_rows = len(dirty_txn)

    # 1. Inconsistent text formatting (18 rows: casing & extra whitespace)
    fmt_indices = rng.choice(n_rows, size=18, replace=False)
    for idx in fmt_indices[:9]:
        cat_val = str(dirty_txn.loc[idx, "category"])
        dirty_txn.loc[idx, "category"] = f"  {cat_val.lower()} " if idx % 2 == 0 else cat_val.upper()
    for idx in fmt_indices[9:]:
        pm_val = str(dirty_txn.loc[idx, "payment_method"])
        dirty_txn.loc[idx, "payment_method"] = f" {pm_val.lower()}  "

    # 2. Incorrect / non-ISO date formats (12 rows)
    available = list(set(range(n_rows)) - set(fmt_indices))
    date_indices = rng.choice(available, size=12, replace=False)
    for i, idx in enumerate(date_indices):
        iso = str(dirty_txn.loc[idx, "transaction_date"])
        dt = pd.to_datetime(iso)
        if i < 4:
            dirty_txn.loc[idx, "transaction_date"] = dt.strftime("%d-%m-%Y")
        elif i < 8:
            dirty_txn.loc[idx, "transaction_date"] = dt.strftime("%d/%m/%Y")
        else:
            dirty_txn.loc[idx, "transaction_date"] = dt.strftime("%d-%b-%Y")

    # 3. Missing values (12 rows across payment_method, description, month)
    available = list(set(available) - set(date_indices))
    miss_indices = rng.choice(available, size=12, replace=False)
    for idx in miss_indices[:4]:
        dirty_txn.loc[idx, "payment_method"] = np.nan
    for idx in miss_indices[4:8]:
        dirty_txn.loc[idx, "description"] = np.nan
    for idx in miss_indices[8:12]:
        dirty_txn.loc[idx, "month"] = np.nan

    # 4. Exact duplicate records (8 rows appended)
    dup_indices = rng.choice(n_rows, size=8, replace=False)
    dup_rows = dirty_txn.iloc[dup_indices].copy()
    dirty_txn = pd.concat([dirty_txn, dup_rows], ignore_index=True)

    # 5. Invalid / unrecoverable records to quarantine (7 rows appended)
    next_id = len(txn_df) + 1
    invalid_rows = pd.DataFrame([
        {
            "transaction_id": f"TXN{next_id:04d}",
            "transaction_date": "2025-04-12",
            "transaction_type": "Expense",
            "category": "Food & Dining",
            "subcategory": "Food Delivery",
            "amount_inr": -450.00,
            "payment_method": "UPI",
            "description": "Corrupted negative refund entry",
            "month": "2025-04",
        },
        {
            "transaction_id": f"TXN{next_id + 1:04d}",
            "transaction_date": "2025-06-18",
            "transaction_type": "Expense",
            "category": "Shopping",
            "subcategory": "Clothing",
            "amount_inr": 0.00,
            "payment_method": "Debit Card",
            "description": "Zero-amount test swipe",
            "month": "2025-06",
        },
        {
            "transaction_id": f"TXN{next_id + 2:04d}",
            "transaction_date": "2025-09-05",
            "transaction_type": "Expense",
            "category": "Transportation",
            "subcategory": "Cab & Auto",
            "amount_inr": -1200.00,
            "payment_method": "Credit Card",
            "description": "Negative charge error",
            "month": "2025-09",
        },
        {
            "transaction_id": f"TXN{next_id + 3:04d}",
            "transaction_date": "2025-08-14",
            "transaction_type": "Expense",
            "category": "Utilities",
            "subcategory": "Electricity",
            "amount_inr": np.nan,
            "payment_method": "Net Banking",
            "description": "Missing bill amount",
            "month": "2025-08",
        },
        {
            "transaction_id": f"TXN{next_id + 4:04d}",
            "transaction_date": "2025-11-20",
            "transaction_type": "Expense",
            "category": "Healthcare",
            "subcategory": "Pharmacy",
            "amount_inr": np.nan,
            "payment_method": "Cash",
            "description": "Unreadable receipt amount",
            "month": "2025-11",
        },
        {
            "transaction_id": f"TXN{next_id + 5:04d}",
            "transaction_date": "2025-02-30",
            "transaction_type": "Expense",
            "category": "Entertainment",
            "subcategory": "Movies & Events",
            "amount_inr": 420.00,
            "payment_method": "UPI",
            "description": "Impossible calendar date",
            "month": "2025-02",
        },
        {
            "transaction_id": f"TXN{next_id + 6:04d}",
            "transaction_date": "invalid-date",
            "transaction_type": "Expense",
            "category": "Education",
            "subcategory": "Books & Supplies",
            "amount_inr": 650.00,
            "payment_method": "Debit Card",
            "description": "Corrupted date string",
            "month": "2025-07",
        },
    ])
    dirty_txn = pd.concat([dirty_txn, invalid_rows], ignore_index=True)

    # Shuffle rows so issues are realistically distributed
    dirty_txn = dirty_txn.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)

    # Also inject minor issues into budgets_raw.csv (3 casing issues + 2 duplicates)
    dirty_budget = budget_df.copy()
    dirty_budget.loc[0, "category"] = f"  {str(dirty_budget.loc[0, 'category']).lower()} "
    dirty_budget.loc[10, "category"] = str(dirty_budget.loc[10, "category"]).upper()
    dirty_budget.loc[25, "category"] = f"{str(dirty_budget.loc[25, 'category']).lower()} "
    dirty_budget = pd.concat([dirty_budget, dirty_budget.iloc[[4, 19]]], ignore_index=True)

    return dirty_txn, dirty_budget


def main() -> None:
    random.seed(RANDOM_SEED)
    rng = np.random.default_rng(RANDOM_SEED)

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    clean_txn = generate_transactions(rng)
    clean_budget = generate_budgets()
    raw_txn, raw_budget = inject_dirty_data(clean_txn, clean_budget, rng)

    txn_path = RAW_DIR / "transactions_raw.csv"
    budget_path = RAW_DIR / "budgets_raw.csv"

    raw_txn.to_csv(txn_path, index=False)
    raw_budget.to_csv(budget_path, index=False)

    print(f"[P4] Synthetic dataset generated (seed={RANDOM_SEED}):")
    print(f"     -> {txn_path.relative_to(PROJECT_ROOT)} ({len(raw_txn)} raw rows)")
    print(f"     -> {budget_path.relative_to(PROJECT_ROOT)} ({len(raw_budget)} raw rows)")


if __name__ == "__main__":
    main()
