# Power BI Desktop Build Guide (`personal_expense_dashboard.pbix`)

> **Environment note:** Power BI Desktop (`.pbix` authoring) is a Windows GUI desktop application and was not installed in the automated build environment. Follow these exact steps on Windows with Power BI Desktop to generate `powerbi/personal_expense_dashboard.pbix` from the verified data model and OpenDesignMD (`canadaspends`) theme.

---

## 1. Load Data (Star Schema)

Open **Power BI Desktop** → **Get Data → Text/CSV** (or connect directly to Oracle Database using `VW_MONTHLY_SPEND_SUMMARY`, `FACT_TRANSACTIONS`, `DIM_DATE`, `DIM_CATEGORY`, `FACT_BUDGET`, `BUDGET_BREACH_LOG`):

1. `data/processed/fact_transactions.csv`
2. `data/processed/dim_date.csv`
3. `data/processed/dim_category.csv`
4. `data/processed/fact_budget.csv`
5. `data/processed/budget_breach_summary.csv`

### Model Relationships (Star Schema)
In **Model View**, verify the following 1-to-Many (`1:*`) single-direction relationships:
- `dim_date[date_key]` (`1`) → `fact_transactions[date_key]` (`*`)
- `dim_category[category_id]` (`1`) → `fact_transactions[category_id]` (`*`)
- `dim_category[category_id]` (`1`) → `fact_budget[category_id]` (`*`)
- `dim_category[category_id]` (`1`) → `budget_breach_summary[category_id]` (`*`)

---

## 2. Apply the `canadaspends` Minimal Finance Theme

1. Go to **View → Themes → Browse for themes**.
2. Select `powerbi/canadaspends_theme.json`.
   - Canvas background: `#FAF9F5` (warm cream)
   - Card surface: `#FFFFFF` with `1px` `#E5E7EB` border, `4px` corner radius, zero drop shadow
   - Breach / Primary accent: `#932F2F`
   - Primary spend data series: `#335B6B`, `#364153`, `#A9A79F`

---

## 3. Add DAX Measures

Create a `_Measures` table (or place inside `fact_transactions`) and paste the formulas from `powerbi/dax_measures.dax`.

---

## 4. Required Report Page Layout & Visuals

| Zone | Visual Type | Fields / Configuration |
|---|---|---|
| **Header & Slicers** | Two **Slicer** visuals | `dim_date[year_month]` (Dropdown/Tile) and `dim_category[category_name]` (Dropdown with "Select All"). |
| **KPI Summary Row** | Four **Card** visuals | 1. `Total Monthly Spend` (`₹#,##0.00`)<br>2. `Configured Budget` (`₹#,##0.00`)<br>3. `Budget Utilisation %` (`0.0%`)<br>4. `Breached Category-Months` (`#932F2F` callout color) |
| **Category Breakdown (FR-09)** | **Pie Chart** | Legend: `dim_category[category_name]` · Values: `[Total Monthly Spend]` · Retain `Uncategorised` slice explicitly. |
| **Monthly Trend Line (FR-09)** | **Line Chart** | X-Axis: `dim_date[year_month]` (sort ascending) · Y-Axis: `[Total Monthly Spend]` (`#335B6B`) and `[Configured Budget]` (`#A9A79F` dashed). |
| **Budget Breach Matrix (FR-07 / FR-10)** | **Matrix / Table with Drill-Down** | Rows hierarchy: `dim_category[category_group]` → `dim_category[category_name]` → `fact_transactions[description_clean]` → `fact_transactions[transaction_id]`<br>Values: `[Total Monthly Spend]`, `[Configured Budget]`, `[Budget Utilisation %]`, `[Budget Breach Status]` (conditional formatting `#932F2F` for `BREACH`). |
| **Interactive Drill-Down (FR-10)** | Enable **Drill-down** icon on both the Pie Chart (`category_group` → `category_name` → `transaction_type`) and Matrix (`category_name` → `full_date` → `transaction_id` + `source_reference`). |
| **Empty-State Overlay** | **Card** visual | Bind to `[Empty State Message]` so zero-row filter combinations display a clean message rather than blank white space. |

Save the completed file as `powerbi/personal_expense_dashboard.pbix`.
