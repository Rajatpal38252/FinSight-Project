# FinSight — Personal Finance Analytics

Personal Expense Tracker and Budget Dashboard built using Python, SQL and Power BI.

## Project Overview

FinSight is an end-to-end financial analytics project designed to analyze income, expenditure, savings, spending patterns and monthly budgets.

## Key Features

- Automated synthetic data generation
- Data cleaning and quality auditing
- Six-table dimensional data model
- Eight analytical SQL queries
- 14 DAX measures
- Five main Power BI dashboard pages
- Two dedicated tooltip pages
- Automated data pipeline testing

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python, Pandas, NumPy |
| Database | SQLite, Oracle SQL, PL/SQL |
| Visualization | Power BI, Matplotlib, Seaborn |
| Analysis | Jupyter Notebook |
| Version Control | Git and GitHub |

## Financial Results

| Metric | Value |
|---|---:|
| Total Income | ₹588,272.40 |
| Total Expenditure | ₹483,231.21 |
| Net Savings | ₹105,041.19 |
| Savings Rate | 17.86% |
| Annual Budget | ₹524,400.00 |
| Budget Utilization | 92.15% |
| Valid Transactions | 659 |
| Monthly Category Budgets | 96 |
| Reported Pipeline Tests | 10/10 Passed |

## Power BI Dashboard

Open `dashboard/FinSight_Enhanced.pbix` in Microsoft Power BI Desktop.

### Dashboard Pages

1. Financial Overview
2. Expense Analysis
3. Budget and Savings Analysis
4. Category Details
5. Financial Intelligence

## Project Structure

- `data/` — Raw and cleaned datasets
- `src/` — Python processing scripts
- `sql/` — SQLite and Oracle SQL scripts
- `notebooks/` — Exploratory data analysis
- `dashboard/` — Power BI dashboard and DAX measures
- `tests/` — Automated validation tests
- `run_project.py` — Master pipeline runner
- `requirements.txt` — Python dependencies

## Installation and Execution

Run these commands from the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_project.py
```

## Key Findings

- Food & Dining accounts for 29.48% of total expenditure.
- Shopping, Food & Dining and Utilities exceed their annual category budgets.
- UPI accounts for 55.86% of expense transactions.
- Annual savings rate is 17.86%.

## Dataset Disclosure

All financial records are synthetic, generated using random seed 42, and cover January to December 2025. No real banking or personal financial data is used.

## Limitations

- The project uses synthetic financial data.
- Oracle SQL and PL/SQL scripts were successfully executed and validated using Oracle FreeSQL. All six tables, 1,149 imported records, eight analytical queries, and the PL/SQL budget reporting procedure were verified.
- The five-page Power BI dashboard was manually checked in Power BI Desktop, including month, category and payment method slicers and category drill-through. Some visual and DAX context refinements remain.
- Automated tests validate the data pipeline rather than the dashboard interface.

## AI Usage Disclosure

AI assistance was used for code generation, documentation, dashboard development and testing support.

## Academic Project

Project No. 09 — Personal Expense Tracker and Budget Dashboard.
## Project Demo Video

[Watch FinSight Demo](https://drive.google.com/file/d/1XOEEOU51ykCd5RnLa4IKcW_BrCUFSyQm/view?usp=sharing)

## Project Demo Video

[Watch FinSight Demo](https://drive.google.com/file/d/1XOEEOU51ykCd5RnLa4IKcW_BrCUFSyQm/view?usp=sharing)
