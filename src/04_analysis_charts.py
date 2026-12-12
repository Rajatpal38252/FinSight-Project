"""
04_analysis_charts.py
---------------------
Computes core personal finance KPIs from data/clean/ CSV files, handles
division-by-zero and missing values safely, saves KPI metrics to
reports/kpis.json, and generates four publication-ready charts saved under
reports/charts/.

Assumptions:
    - All monetary amounts are in Indian Rupees (INR).
    - Savings rate = (Total Income - Total Expense) / Total Income * 100
      (returns 0.0 if Total Income == 0).
    - Budget utilization = Total Expense / Total Budget * 100
      (returns 0.0 if Total Budget == 0).
    - Budget tables apply strictly to Expense categories; Income categories
      are excluded from budget utilization totals.
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

# FinSight Color Palette
NAVY = "#0F172A"
SLATE = "#334155"
CYAN = "#06B6D4"
TEAL = "#0D9488"
GREEN = "#10B981"
RED = "#EF4444"
ORANGE = "#F97316"
GRID_COLOR = "#E2E8F0"


def format_inr(value: float, _pos=None) -> str:
    """Format numeric INR values compactly for chart axes."""
    if abs(value) >= 100000:
        return f"₹{value / 100000:.1f}L"
    if abs(value) >= 1000:
        return f"₹{value / 1000:.0f}k"
    return f"₹{value:.0f}"


def compute_kpis(txn_df: pd.DataFrame, budget_df: pd.DataFrame) -> dict:
    """Calculate all FinSight KPIs directly from cleaned CSV data."""
    income_df = txn_df[txn_df["transaction_type"] == "Income"]
    expense_df = txn_df[txn_df["transaction_type"] == "Expense"]

    total_income = float(income_df["amount_inr"].sum())
    total_expense = float(expense_df["amount_inr"].sum())
    net_savings = round(total_income - total_expense, 2)
    savings_rate = round((net_savings / total_income) * 100.0, 2) if total_income > 0 else 0.0

    total_budget = float(budget_df["budget_amount_inr"].sum())
    budget_utilization = round((total_expense / total_budget) * 100.0, 2) if total_budget > 0 else 0.0

    num_months = max(int(txn_df["month"].nunique()), 1)
    avg_monthly_expense = round(total_expense / num_months, 2)
    avg_monthly_income = round(total_income / num_months, 2)

    cat_spend = expense_df.groupby("category")["amount_inr"].sum().sort_values(ascending=False)
    highest_cat = str(cat_spend.index[0]) if not cat_spend.empty else "N/A"
    highest_cat_spend = round(float(cat_spend.iloc[0]), 2) if not cat_spend.empty else 0.0

    # Category-level over-budget count
    cat_budget = budget_df.groupby("category")["budget_amount_inr"].sum()
    merged_cat = pd.DataFrame({"budget": cat_budget, "actual": cat_spend}).fillna(0.0)
    over_budget_cats = merged_cat[merged_cat["actual"] > merged_cat["budget"]].index.tolist()

    # Top payment method by count among expenses
    pm_counts = expense_df["payment_method"].value_counts()
    top_pm = str(pm_counts.index[0]) if not pm_counts.empty else "N/A"
    top_pm_share = round(float(pm_counts.iloc[0]) / len(expense_df) * 100.0, 2) if len(expense_df) > 0 else 0.0

    return {
        "currency": "INR",
        "months_covered": num_months,
        "total_transactions": int(len(txn_df)),
        "income_transactions": int(len(income_df)),
        "expense_transactions": int(len(expense_df)),
        "total_income_inr": round(total_income, 2),
        "total_expense_inr": round(total_expense, 2),
        "net_savings_inr": net_savings,
        "savings_rate_pct": savings_rate,
        "total_budget_inr": round(total_budget, 2),
        "budget_utilization_pct": budget_utilization,
        "avg_monthly_income_inr": avg_monthly_income,
        "avg_monthly_expense_inr": avg_monthly_expense,
        "highest_spending_category": highest_cat,
        "highest_category_spend_inr": highest_cat_spend,
        "over_budget_categories": over_budget_cats,
        "top_payment_method": top_pm,
        "top_payment_method_expense_share_pct": top_pm_share,
    }


def setup_plot_style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "figure.dpi": 150,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "grid.color": GRID_COLOR,
        "grid.linestyle": "--",
        "grid.alpha": 0.7,
    })


def chart_monthly_income_expense(txn_df: pd.DataFrame, out_path: Path) -> None:
    monthly = (
        txn_df.pivot_table(
            index="month",
            columns="transaction_type",
            values="amount_inr",
            aggfunc="sum",
            fill_value=0.0,
        )
        .sort_index()
    )
    labels = [pd.to_datetime(f"{m}-01").strftime("%b\n%y") for m in monthly.index]
    x = range(len(labels))

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.plot(x, monthly["Income"], marker="o", linewidth=2.5, color=GREEN, label="Monthly Income")
    ax.plot(x, monthly["Expense"], marker="s", linewidth=2.5, color=CYAN, label="Monthly Expense")
    ax.fill_between(x, monthly["Income"], monthly["Expense"],
                    where=(monthly["Income"] >= monthly["Expense"]),
                    color=GREEN, alpha=0.10, interpolate=True)

    for xi, (inc, exp) in enumerate(zip(monthly["Income"], monthly["Expense"])):
        inc_offset = 9 if inc >= exp else -14
        exp_offset = -14 if inc >= exp else 9
        ax.annotate(f"₹{inc/1000:.1f}k", (xi, inc), textcoords="offset points", xytext=(0, inc_offset),
                    ha="center", fontsize=7.5, color="#047857", fontweight="bold")
        ax.annotate(f"₹{exp/1000:.1f}k", (xi, exp), textcoords="offset points", xytext=(0, exp_offset),
                    ha="center", fontsize=7.5, color="#0E7490", fontweight="bold")

    ax.set_title("FinSight — Monthly Income vs Expenditure Trend (2025)", pad=24, color=NAVY)
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount (INR)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.set_ylim(0, max(monthly["Income"].max(), monthly["Expense"].max()) * 1.18)
    ax.legend(frameon=True, loc="upper center", bbox_to_anchor=(0.5, 1.04), ncol=2)
    sns.despine()
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def chart_category_expenditure(txn_df: pd.DataFrame, out_path: Path) -> None:
    exp = txn_df[txn_df["transaction_type"] == "Expense"]
    cat = exp.groupby("category")["amount_inr"].sum().sort_values(ascending=True)
    total = cat.sum()

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    colors = [TEAL if i < len(cat) - 1 else CYAN for i in range(len(cat))]
    bars = ax.barh(cat.index, cat.values, color=colors, height=0.62, edgecolor="none")

    for bar, val in zip(bars, cat.values):
        pct = (val / total) * 100 if total > 0 else 0
        ax.text(
            val + total * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"₹{val:,.0f} ({pct:.1f}%)",
            va="center",
            fontsize=8.5,
            color=NAVY,
            fontweight="bold",
        )

    ax.set_title("FinSight — Category-Wise Expenditure Breakdown (2025)", pad=14, color=NAVY)
    ax.set_xlabel("Total Expenditure (INR)")
    ax.set_ylabel("Expense Category")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.set_xlim(0, cat.max() * 1.28)
    sns.despine()
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def chart_budget_vs_actual(txn_df: pd.DataFrame, budget_df: pd.DataFrame, out_path: Path) -> None:
    exp = txn_df[txn_df["transaction_type"] == "Expense"]
    actual = exp.groupby("category")["amount_inr"].sum()
    budget = budget_df.groupby("category")["budget_amount_inr"].sum()
    comp = pd.DataFrame({"Budget": budget, "Actual": actual}).fillna(0.0)
    comp = comp.sort_values("Actual", ascending=False)

    x = range(len(comp))
    width = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    ax.bar([i - width / 2 for i in x], comp["Budget"], width=width, label="Annual Budget", color="#94A3B8")

    actual_colors = [RED if act > bud else GREEN for act, bud in zip(comp["Actual"], comp["Budget"])]
    bars_act = ax.bar([i + width / 2 for i in x], comp["Actual"], width=width, label="Actual Spend (Green=Under, Red=Over)", color=actual_colors)

    for bar, act, bud in zip(bars_act, comp["Actual"], comp["Budget"]):
        util = (act / bud) * 100 if bud > 0 else 0
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            act + comp[["Budget", "Actual"]].to_numpy().max() * 0.015,
            f"{util:.0f}%",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color=RED if act > bud else "#047857",
        )

    ax.set_title("FinSight — Annual Budget vs Actual Expenditure by Category", pad=14, color=NAVY)
    ax.set_xlabel("Expense Category")
    ax.set_ylabel("Amount (INR)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(comp.index, rotation=22, ha="right")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.set_ylim(0, comp[["Budget", "Actual"]].to_numpy().max() * 1.18)
    ax.legend(frameon=True, loc="upper right")
    sns.despine()
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def chart_monthly_savings(txn_df: pd.DataFrame, budget_df: pd.DataFrame, out_path: Path) -> None:
    monthly = (
        txn_df.pivot_table(
            index="month",
            columns="transaction_type",
            values="amount_inr",
            aggfunc="sum",
            fill_value=0.0,
        )
        .sort_index()
    )
    monthly["Net Savings"] = monthly["Income"] - monthly["Expense"]
    monthly["Savings Rate (%)"] = (monthly["Net Savings"] / monthly["Income"].replace(0, pd.NA)) * 100.0
    monthly["Savings Rate (%)"] = monthly["Savings Rate (%)"].fillna(0.0)

    monthly_bud = budget_df.groupby("month")["budget_amount_inr"].sum().reindex(monthly.index, fill_value=0.0)
    monthly["Overspend"] = monthly["Expense"] > monthly_bud

    labels = [pd.to_datetime(f"{m}-01").strftime("%b") for m in monthly.index]
    x = range(len(labels))
    bar_colors = [ORANGE if ov else GREEN for ov in monthly["Overspend"]]

    fig, ax1 = plt.subplots(figsize=(10.5, 5.2))
    bars = ax1.bar(x, monthly["Net Savings"], color=bar_colors, width=0.58, alpha=0.88,
                   label="Net Savings (Orange = Month Exceeded Total Budget)")
    ax1.axhline(0, color=SLATE, linewidth=0.9)

    for bar, val in zip(bars, monthly["Net Savings"]):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + (800 if val >= 0 else -1600),
            f"₹{val/1000:.1f}k",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color=NAVY,
        )

    ax1.set_ylabel("Net Savings (INR)", color=NAVY)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax1.set_ylim(min(0, monthly["Net Savings"].min() * 1.2), monthly["Net Savings"].max() * 1.22)
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(labels)
    ax1.set_xlabel("Month (2025)")

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["Savings Rate (%)"], color=NAVY, marker="o", linewidth=2.0, linestyle="-", label="Savings Rate (%)")
    ax2.set_ylabel("Savings Rate (%)", color=NAVY)
    ax2.set_ylim(0, max(monthly["Savings Rate (%)"].max() * 1.25, 50))
    ax2.grid(False)

    ax1.set_title("FinSight — Monthly Net Savings & Savings Rate Analysis (2025)", pad=14, color=NAVY)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, fontsize=8.5)
    sns.despine(right=False)
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    setup_plot_style()

    txn_df = pd.read_csv(CLEAN_DIR / "transactions_clean.csv")
    budget_df = pd.read_csv(CLEAN_DIR / "budgets_clean.csv")

    kpis = compute_kpis(txn_df, budget_df)
    kpis_path = REPORTS_DIR / "kpis.json"
    kpis_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    chart_monthly_income_expense(txn_df, CHARTS_DIR / "01_monthly_income_vs_expense.png")
    chart_category_expenditure(txn_df, CHARTS_DIR / "02_category_expenditure.png")
    chart_budget_vs_actual(txn_df, budget_df, CHARTS_DIR / "03_budget_vs_actual.png")
    chart_monthly_savings(txn_df, budget_df, CHARTS_DIR / "04_monthly_savings_and_overspend.png")

    print("[P9] KPI calculation and visualization completed:")
    print(f"     -> Total Income:       INR {kpis['total_income_inr']:,.2f}")
    print(f"     -> Total Expense:      INR {kpis['total_expense_inr']:,.2f}")
    print(f"     -> Net Savings:        INR {kpis['net_savings_inr']:,.2f} ({kpis['savings_rate_pct']:.2f}%)")
    print(f"     -> Total Budget:       INR {kpis['total_budget_inr']:,.2f} (Utilization: {kpis['budget_utilization_pct']:.2f}%)")
    print(f"     -> Top Category:       {kpis['highest_spending_category']} (INR {kpis['highest_category_spend_inr']:,.2f})")
    print("     -> Saved reports/kpis.json and 4 charts in reports/charts/")


if __name__ == "__main__":
    main()
