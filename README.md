# Personal Expense Tracker and Budget Dashboard (Project No. 9)

**Domain:** Banking and Finance  
**Stack:** Python (ETL & Categorisation) · Oracle SQL & PL/SQL (Star Schema & Budget Checks) · Power BI (Monthly Spend Analytics)  
**Design System:** [`canadaspends`](DESIGN.md) selected from [OpenDesignMD](https://opendesignmd.com/api/designs.json) (`minimal`, `dashboard`, `warm`, light mode)

---

## 1. Overview & Problem Statement

Raw personal expense CSV exports contain mixed date formats, inconsistent merchant descriptions, positive/negative refund notations, duplicate rows, and unmapped vendors. Reviewing raw files month by month makes it difficult to reconcile totals or spot budget overruns reliably.

This project implements a reproducible end-to-end analytics pipeline:
1. **Python ETL (`python/expense_pipeline.py`)**: Cleans raw CSV transactions, enforces strict calendar date parsing on month-end boundaries, retains refunds with consistent negative net amounts, retains unmapped entries as `Uncategorised`, and quarantines defective rows with reason codes.
2. **Oracle SQL & PL/SQL (`oracle/`)**: Persists transactions in a 5-table Star Schema (`DIM_DATE`, `DIM_CATEGORY`, `FACT_BUDGET`, `FACT_TRANSACTIONS`, `BUDGET_BREACH_LOG`) and runs `PR_CHECK_MONTHLY_BUDGETS` to flag category-month budget breaches.
3. **Monthly Reconciliation (`python/verify_reconciliation.py`)**: Verifies `0.00` variance between the raw source CSV, Python outputs, and SQL queries across all months (`2026-01` to `2026-06`).
4. **Power BI & Minimal Finance UI (`powerbi/`, `docs/dashboard_preview.html`)**: Styled using the OpenDesignMD `canadaspends` minimal design system (`#FAF9F5` warm cream canvas, `#FFFFFF` bordered cards, `#335B6B` spend series, `#932F2F` breach highlight).

Full problem statement and KPI formulas are documented in [`docs/problem_statement_and_kpis.md`](docs/problem_statement_and_kpis.md).

---

## 2. Star Schema & Data Model

![Star Schema ER Diagram](diagrams/er_star_schema.png)

- **Documented Sign Convention:** `EXPENSE` → `net_amount = +gross_amount`; `REFUND` → `net_amount = -gross_amount`.
- **Uncategorised Rule:** Unmapped merchants remain visible under `category_id = 99` (`Uncategorised`, `is_uncategorised = 'Y'`).
- **Source Traceability:** Every row retains `source_reference` (`raw_expenses.csv:row_NNN`).

---

## 3. Repository Structure

```text
personal-expense-tracker/
├── data/
│   ├── raw/
│   │   ├── raw_expenses.csv                    # 235 synthetic raw records (incl. edge cases)
│   │   └── monthly_budgets.csv                 # 48 category-month budget targets
│   └── processed/
│       ├── fact_transactions.csv               # 229 validated transactions
│       ├── dim_date.csv                        # Calendar dimension with is_month_end flag
│       ├── dim_category.csv                    # 9 categories (incl. 99 Uncategorised)
│       ├── fact_budget.csv                     # Monthly category budgets
│       ├── quarantined_records.csv             # 6 defective rows isolated with reasons
│       ├── budget_breach_summary.csv           # Budget utilisation & breach flags
│       └── reconciliation_summary.csv          # Monthly source vs net spend reconciliation
├── python/
│   ├── generate_sample_data.py                 # Reproducible synthetic CSV generator
│   ├── expense_pipeline.py                     # Core cleaning, categorisation & SQL seed builder
│   ├── verify_reconciliation.py                # Source-to-SQLite star-schema reconciliation
│   ├── generate_artifacts.py                   # ER PNG, PDF reports, notebook, HTML preview
│   └── expense_cleaning_and_categorisation.ipynb
├── oracle/
│   ├── create_tables.sql                       # Oracle DDL + VW_MONTHLY_SPEND_SUMMARY
│   ├── load_data.sql                           # Idempotent Oracle INSERT script
│   ├── budget_check_plsql.sql                  # FN_GET_BREACH_STATUS & PR_CHECK_MONTHLY_BUDGETS
│   └── reconciliation_queries.sql              # Audit & reconciliation SQL queries
├── powerbi/
│   ├── canadaspends_theme.json                 # OpenDesignMD minimal finance Power BI theme
│   ├── dax_measures.dax                        # KPI, breach status, and empty-state DAX
│   └── POWERBI_BUILD_GUIDE.md                  # Step-by-step guide to save .pbix in Power BI Desktop
├── diagrams/
│   ├── er_star_schema.png                      # Star Schema ER diagram
│   └── er_star_schema.mmd                      # Mermaid source
├── reports/
│   ├── data_quality_report.pdf                 # Validation, quarantine & reconciliation evidence
│   └── insights_summary.pdf                    # Executive findings, charts & breach table
├── docs/
│   ├── problem_statement_and_kpis.md           # Scope, rules, and KPI definitions
│   └── dashboard_preview.html                  # Interactive DESIGN.md web preview (GitHub Pages ready)
├── tests/
│   └── test_expense_pipeline.py                # Key test cases & reconciliation assertions
├── demo/
│   ├── demo_walkthrough_script.md              # 3-minute HCL submission video script
│   └── demo_video_link.txt                     # Demo video URL reference
├── DESIGN.md                                   # Selected OpenDesignMD spec (canadaspends)
├── requirements.txt
└── README.md
```

---

## 4. Quickstart & Reproducible Execution

### A. Python Cleaning, Reconciliation & Artifact Generation
```bash
pip install -r requirements.txt
python python/generate_sample_data.py
python python/expense_pipeline.py
python python/verify_reconciliation.py
python python/generate_artifacts.py
python tests/test_expense_pipeline.py
```

### B. Verified Output Summary (Jan 2026 – Jun 2026)
- **Raw CSV Records:** `235` → **Valid:** `229` · **Quarantined:** `6` (2 duplicate IDs, 2 missing/N/A amounts, 1 zero amount, 1 invalid date `2026-02-30`).
- **Key Test Cases Verified:**
  - *Uncategorised expenses:* `8` transactions retained under `Uncategorised` (`INR 3,705.50`).
  - *Refund entries:* `12` refunds retained (`-INR 615.50/month`, `INR 3,693.00` total offset).
  - *Month-end boundaries:* Late-night transactions on `Jan 31`, `Feb 28`, `Mar 31`, `Apr 30`, `May 31`, and `Jun 30` map to exact calendar months with `0.00` variance.
- **Monthly Net Spend Reconciliation (`0.00` variance across all 6 months):**
  - `2026-01`: `INR 22,953.92` | `2026-02`: `INR 27,442.78` | `2026-03`: `INR 30,732.76`
  - `2026-04`: `INR 29,309.99` | `2026-05`: `INR 27,866.86` | `2026-06`: `INR 23,250.76`
- **PL/SQL Budget Breaches Flagged (`6`):** `2026-02 Dining & Food` (115.2%), `2026-03 Shopping` (146.8%), `2026-03 Transport` (101.5%), `2026-04 Entertainment` (147.3%), `2026-05 Dining & Food` (116.3%), `2026-05 Shopping` (104.6%).

---

## 5. Manual Steps for External Desktop Tools

> In accordance with project verification guidelines, binary `.pbix` authoring and live Oracle DB execution require external desktop/database installations not present in the build sandbox:

1. **Oracle Database (SQL\*Plus / SQL Developer / Oracle Live SQL):**
   Run the scripts in exact order:
   1. `@oracle/create_tables.sql`
   2. `@oracle/load_data.sql`
   3. `@oracle/budget_check_plsql.sql`
   4. `@oracle/reconciliation_queries.sql`
   *(Note: A local relational SQLite mirror in `python/verify_reconciliation.py` was executed and verified all SQL aggregations and breach flags with `0.00` variance.)*

2. **Power BI Desktop (`.pbix` generation):**
   Open Power BI Desktop on Windows and follow [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md) to import `data/processed/*.csv`, apply `powerbi/canadaspends_theme.json`, paste `powerbi/dax_measures.dax`, and save `powerbi/personal_expense_dashboard.pbix`.
   *(In the meantime, open [`docs/dashboard_preview.html`](docs/dashboard_preview.html) in any browser—or enable GitHub Pages on `/docs`—to interact with the live `DESIGN.md` dashboard preview.)*

3. **Demo Video & GitHub Submission:**
   Record your walkthrough using [`demo/demo_walkthrough_script.md`](demo/demo_walkthrough_script.md), upload it, update [`demo/demo_video_link.txt`](demo/demo_video_link.txt), and push to your GitHub repository.

---

## 6. Deliverables Checklist

| Deliverable | Status | Location |
|---|---|---|
| Problem statement & KPI definitions | Complete | [`docs/problem_statement_and_kpis.md`](docs/problem_statement_and_kpis.md) |
| ER / Star-Schema diagram | Complete | [`diagrams/er_star_schema.png`](diagrams/er_star_schema.png) |
| Python cleaning script & notebook | Complete & Verified | [`python/expense_pipeline.py`](python/expense_pipeline.py), [`python/expense_cleaning_and_categorisation.ipynb`](python/expense_cleaning_and_categorisation.ipynb) |
| Oracle SQL & PL/SQL scripts | Complete (ready for Oracle DB) | [`oracle/create_tables.sql`](oracle/create_tables.sql), [`oracle/load_data.sql`](oracle/load_data.sql), [`oracle/budget_check_plsql.sql`](oracle/budget_check_plsql.sql) |
| Power BI theme, DAX & build guide | Kit complete (manual `.pbix` save in Power BI Desktop) | [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md), [`docs/dashboard_preview.html`](docs/dashboard_preview.html) |
| Data-quality report (PDF) | Complete & Verified | [`reports/data_quality_report.pdf`](reports/data_quality_report.pdf) |
| Insights summary (PDF) | Complete & Verified | [`reports/insights_summary.pdf`](reports/insights_summary.pdf) |
| README & Demo walkthrough | Complete (add video URL after recording) | [`README.md`](README.md), [`demo/demo_walkthrough_script.md`](demo/demo_walkthrough_script.md) |
