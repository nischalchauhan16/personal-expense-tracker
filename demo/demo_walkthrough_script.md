# 3-Minute Demo Video Walkthrough Script (HCL Internship Submission)

Use this script to record a crisp screen-capture demo (OBS / Loom / Clipchamp) before uploading the link to `demo/demo_video_link.txt`.

---

## Segment 1 — Problem & Architecture (0:00 – 0:40)
- Show `README.md` and `diagrams/er_star_schema.png`.
- Explain the goal: transform messy raw expense CSVs into a reconciled Oracle Star Schema (`DIM_DATE`, `DIM_CATEGORY`, `FACT_BUDGET`, `FACT_TRANSACTIONS`, `BUDGET_BREACH_LOG`) and Power BI dashboard.
- Highlight the design choice: minimal finance palette (`canadaspends` from OpenDesignMD `DESIGN.md`).

## Segment 2 — Python Cleaning, Categorisation & Key Test Cases (0:40 – 1:30)
- Run in terminal:
  ```powershell
  python python/expense_pipeline.py
  python python/verify_reconciliation.py
  ```
- Show the 3 PRD test cases in `data/processed/fact_transactions.csv` and `reports/data_quality_report.pdf`:
  1. **Uncategorised expenses**: 8 unmapped transactions retained under `category_id = 99` (`Uncategorised`).
  2. **Refunds**: 12 refund records retained with negative `net_amount` (`-615.50` per month).
  3. **Month-end boundaries**: Late-night timestamps (`2026-01-31 23:55:00`, `2026-02-28`, etc.) stay in exact calendar months, with `0.00` reconciliation variance.
- Briefly show `quarantined_records.csv` (6 defective rows isolated with reason codes, never silently dropped).

## Segment 3 — Oracle SQL & PL/SQL Budget Check (1:30 – 2:10)
- Walk through `oracle/create_tables.sql`, `oracle/load_data.sql`, and `oracle/budget_check_plsql.sql` (`FN_GET_BREACH_STATUS` + `PR_CHECK_MONTHLY_BUDGETS`).
- Point out the 6 detected budget breaches (`2026-02 Dining & Food`, `2026-03 Shopping & Transport`, `2026-04 Entertainment`, `2026-05 Dining & Food & Shopping`).

## Segment 4 — Power BI Dashboard & Interactive Preview (2:10 – 3:00)
- Open `powerbi/personal_expense_dashboard.pbix` (or `docs/dashboard_preview.html` in browser if showcasing live interactions):
  - Demonstrate **Month Slicer** and **Category Slicer**.
  - Show the **Category Pie Chart** (including `Uncategorised`) and **Monthly Spending Trend Line**.
  - Click a category slice to demonstrate **drill-down** to the transaction ledger with `source_reference`.
  - Show `reports/insights_summary.pdf` to wrap up.
