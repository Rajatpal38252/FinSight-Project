# FinSight — Power BI Desktop Dashboard Build Guide (P12–P13)

> **Important Disclosure:** A `.pbix` binary file cannot be authored directly outside Microsoft Power BI Desktop without risking file corruption. Therefore, no fake `.pbix` file is included. Instead, this guide provides exact click-by-click instructions, a ready-to-import theme ([`PowerBI_Theme.json`](PowerBI_Theme.json)), a complete DAX measure library ([`DAX_Measures.txt`](DAX_Measures.txt)), and a labeled static design preview ([`Dashboard_Preview.png`](Dashboard_Preview.png)) so you can build `FinSight.pbix` in ~20 minutes.

---

## Step 1: Prerequisite Check
Before opening Power BI Desktop, ensure you have already run:
```bash
python run_project.py
```
This guarantees all six star-schema CSV tables exist in `data/clean/`:
- `fact_transactions.csv`
- `fact_budgets.csv`
- `dim_date.csv`
- `dim_month.csv`
- `dim_category.csv`
- `dim_payment_method.csv`

---

## Step 2: Import Cleaned CSV Files into Power BI Desktop
1. Open **Microsoft Power BI Desktop** and click **Blank report**.
2. On the **Home** ribbon, click **Get data** -> **Text/CSV**.
3. Navigate to your `FinSight/data/clean/` folder and load `fact_transactions.csv`, then click **Load**.
4. Repeat **Get data** -> **Text/CSV** for the remaining five tables:
   - `fact_budgets.csv`
   - `dim_date.csv`
   - `dim_month.csv`
   - `dim_category.csv`
   - `dim_payment_method.csv`
5. Click **Transform data** (Power Query Editor) to verify column types:
   - In `dim_date`: set `date_key` to **Date**, `year`/`month_num`/`day_num`/`is_weekend` to **Whole Number**.
   - In `fact_transactions`: set `date_key` to **Date**, `amount_inr` to **Decimal Number** (or Fixed Decimal), `category_id` and `payment_method_id` to **Whole Number**.
   - In `fact_budgets`: set `budget_amount_inr` to **Decimal Number**, `budget_id` and `category_id` to **Whole Number**.
   - Verify **Use First Row as Headers** is applied on all 6 tables.
6. Click **Close & Apply**.

---

## Step 3: Configure Star-Schema Relationships
1. Click the **Model view** icon on the left sidebar (3rd icon).
2. Arrange `dim_month`, `dim_date`, `dim_category`, and `dim_payment_method` on top, and `fact_transactions` + `fact_budgets` below.
3. Verify or drag-and-drop to create these exact **One-to-Many (`1 -> *`) single-direction** relationships:
   - `dim_month[month_year]` **(1)** -> `dim_date[month_year]` **(*)**
   - `dim_month[month_year]` **(1)** -> `fact_budgets[month_year]` **(*)**
   - `dim_date[date_key]` **(1)** -> `fact_transactions[date_key]` **(*)**
   - `dim_category[category_id]` **(1)** -> `fact_transactions[category_id]` **(*)**
   - `dim_category[category_id]` **(1)** -> `fact_budgets[category_id]` **(*)**
   - `dim_payment_method[payment_method_id]` **(1)** -> `fact_transactions[payment_method_id]` **(*)**
4. **Why this matters:** `fact_budgets` connects to `dim_month` and `dim_category`, never directly to `fact_transactions`. This prevents fan-out and ensures budget amounts are never double-counted.

---

## Step 4: Configure the Date Table & Month Sorting
1. Switch to **Table view** (left sidebar, 2nd icon) and select `dim_date`.
2. In the **Table tools** ribbon, click **Mark as date table** -> **Mark as date table**.
3. Select `date_key` as the Date column and click **OK**.
4. Select the `month_name` column in `dim_date` -> **Column tools** -> **Sort by column** -> `month_num`.
5. Repeat for `dim_month[month_name]` -> **Sort by column** -> `month_num` (so Jan..Dec appear chronologically instead of alphabetically!).

---

## Step 5: Apply the FinSight Dark Navy Theme
1. Go to the **View** ribbon -> expand the **Themes** dropdown -> click **Browse for themes**.
2. Select `FinSight/dashboard/PowerBI_Theme.json` and click **Open**.
3. The canvas updates to Dark Navy (`#0B1120`) with card panels (`#111827`) and Cyan/Teal/Green/Red data colors.

---

## Step 6: Create the DAX Measures
1. On the **Home** ribbon, click **Enter data**.
2. Name the empty table `_Measures` and click **Load**.
3. Right-click `_Measures` in the **Data** pane -> **New measure**.
4. Copy each measure from `dashboard/DAX_Measures.txt` one by one:
   - `Total Income`, `Total Expenditure`, `Net Savings`, `Savings Rate`
   - `Total Budget`, `Budget Variance`, `Budget Utilization`, `Budget Status`
   - `Avg Monthly Expenditure`, `Prev Month Expenditure`, `MoM Expense Change %`
   - `Transaction Count`, `Savings Color`, `Budget Status Color`
5. Format currency measures (`Total Income`, `Total Expenditure`, `Net Savings`, `Total Budget`, `Budget Variance`, `Avg Monthly Expenditure`) as **₹ Indian Rupee** with 0 or 2 decimals, and `Savings Rate`, `Budget Utilization`, `MoM Expense Change %` as **Percentage (%)** with 1 or 2 decimals.
6. Optional cleanup: right-click `Column1` inside `_Measures` and click **Hide** so `_Measures` shows with a calculator icon.

---

## Step 7: Build the Three Dashboard Pages

### Page 1: `Financial Overview`
1. **Header Banner:** Text box at top: `FinSight — Personal Finance Analytics | Financial Overview` (White, 18pt Bold).
2. **Slicers (Top or Left Strip):**
   - **Month Slicer:** Slicer visual with `dim_month[month_name]` (Dropdown or Tile style).
   - **Category Slicer:** Slicer visual with `dim_category[category_name]` (Dropdown with Select All enabled).
3. **Top Row — 4 KPI Cards:**
   - Card 1: `[Total Income]` (Accent Cyan/Green)
   - Card 2: `[Total Expenditure]` (Accent Cyan)
   - Card 3: `[Net Savings]` (Conditional formatting: Format -> Callout value -> `fx` -> Field value -> `[Savings Color]`)
   - Card 4: `[Savings Rate]` (Percentage format)
4. **Main Visuals (Bottom Row):**
   - **Left (60% width): Monthly Income vs Expenditure** -> **Line and clustered column chart** (or **Line chart**):
     - X-axis: `dim_month[month_name]`
     - Y-axis: `[Total Income]` (Green `#10B981`) and `[Total Expenditure]` (Cyan `#06B6D4`)
   - **Right (40% width): Category-Wise Spending** -> **Clustered bar chart**:
     - Y-axis: `dim_category[category_name]`
     - X-axis: `[Total Expenditure]`
     - Filter pane on this visual: `dim_category[category_type]` = `Expense`.

### Page 2: `Expense Analysis`
1. **Slicers:** `dim_month[month_name]`, `dim_payment_method[payment_method_name]`.
2. **Top-Left: Category & Subcategory Breakdown** -> **Treemap** or **Stacked bar chart**:
   - Category / Y-axis: `dim_category[category_name]` and `fact_transactions[subcategory]`
   - Values: `[Total Expenditure]`
   - Filter: `dim_category[category_type]` = `Expense`.
3. **Top-Right: Payment Method Distribution** -> **Donut chart**:
   - Legend: `dim_payment_method[payment_method_name]`
   - Values: `[Transaction Count]` (or `[Total Expenditure]`)
   - Filter: `dim_category[category_type]` = `Expense`.
4. **Bottom-Left: Monthly Expenditure Trend** -> **Area chart**:
   - X-axis: `dim_month[month_name]`
   - Y-axis: `[Total Expenditure]` and `[Avg Monthly Expenditure]`.
5. **Bottom-Right: Transaction Detail Table** -> **Table visual**:
   - Columns: `dim_date[date_key]`, `dim_category[category_name]`, `fact_transactions[subcategory]`, `dim_payment_method[payment_method_name]`, `fact_transactions[amount_inr]`, `fact_transactions[description]`.
6. **Configure Drill-Through (on a dedicated hidden page or Page 2):**
   - Create a page named `Category Drill-Through` (or configure on Page 2).
   - In the **Visualizations** pane under **Drill through**, drag `dim_category[category_name]` into the **Add drill-through fields here** well.
   - Power BI automatically adds a **Back** button in the top-left corner.
   - Now, right-clicking any category bar on Page 1 -> **Drill through** -> `Category Drill-Through` filters all subcategory, payment method, and transaction rows for that category!

### Page 3: `Budget and Savings Analysis`
1. **Top Row — 3 KPI Cards:**
   - Card 1: `[Total Budget]`
   - Card 2: `[Budget Utilization]` (Conditional formatting via `[Budget Status Color]`)
   - Card 3: `[Budget Variance]`
2. **Middle-Left: Budget vs Actual Expenditure** -> **Clustered column chart**:
   - X-axis: `dim_category[category_name]`
   - Y-axis: `[Total Budget]` (Slate `#64748B`) and `[Total Expenditure]` (Cyan `#06B6D4`)
   - Filter: `dim_category[category_type]` = `Expense`.
3. **Middle-Right: Monthly Savings Trend** -> **Line and stacked column chart**:
   - X-axis: `dim_month[month_name]`
   - Column Y-axis: `[Net Savings]` (Conditional color `[Savings Color]`)
   - Line Y-axis: `[Savings Rate]`.
4. **Bottom: Category-Wise Budget Status Table** -> **Table visual**:
   - Columns: `dim_category[category_name]`, `[Total Budget]`, `[Total Expenditure]`, `[Budget Variance]`, `[Budget Utilization]`, `[Budget Status]`.
   - Conditional formatting on `[Budget Status]`: Background color -> **Rules** -> `Over Budget` = Red (`#EF4444`), `Near Limit` = Orange (`#F97316`), `Within Budget` = Green (`#10B981`).

---

## Step 8: Save the Power BI File
1. Click **File** -> **Save As**.
2. Save inside `FinSight/dashboard/FinSight.pbix`.
3. Export a PDF or take screenshots of each page (`File -> Export -> Export to PDF`) for your final project report and GitHub `README.md`!
