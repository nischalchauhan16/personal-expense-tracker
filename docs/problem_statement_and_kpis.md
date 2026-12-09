# Problem Statement and KPI Definitions

**Project No. 9 — Personal Expense Tracker and Budget Dashboard**  
**Domain:** Banking and Finance  
**Technology Stack:** Python (cleaning & categorisation) · Oracle SQL & PL/SQL (star-schema storage & budget validation) · Power BI (interactive monthly spend reporting)

---

## 1. Problem Statement

Raw personal expense exports (CSV statements) frequently suffer from inconsistent date formats, erratic merchant descriptions, mixed positive/negative refund notations, duplicate entries, and unmapped merchants. Reviewing raw transactions month by month in flat files makes it difficult to:

1. **Track accurate monthly net spend** without accidentally dropping refunds or misassigning month-end boundary transactions.
2. **Preserve full auditability** when transactions cannot be automatically categorised (`Uncategorised` items must remain visible rather than silently discarded).
3. **Detect budget overruns early** at the category-month grain using repeatable database-level business rules.
4. **Reconcile reporting totals** back to the original source CSV row by row.

This project implements an end-to-end, reproducible data analytics workflow that cleans and categorises raw CSV transactions in Python, persists them in an Oracle relational star schema, flags budget breaches via PL/SQL stored logic, reconciles every monthly total against the source CSV, and delivers an interactive Power BI dashboard with category breakdown, trend analysis, slicers, and transaction-level drill-down.

---

## 2. Documented Business & Data Rules

| Rule Area | Implemented Standard |
|---|---|
| **Refund Sign Convention** | `EXPENSE` records carry `net_amount = +gross_amount` (spend outflow). `REFUND` records are retained and assigned `net_amount = -abs(gross_amount)` (spend offset). Net spend equals `SUM(net_amount)`. |
| **Uncategorised Handling** | Valid transactions that do not match deterministic merchant keyword rules are retained and explicitly tagged `category_name = 'Uncategorised'` (`is_uncategorised = 'Y'`, `category_id = 99`). |
| **Month-End Boundary Dates** | Dates are parsed strictly as calendar dates (`YYYY-MM-DD`) without timezone/UTC shifting, ensuring `Jan 31`, `Feb 28`, `Mar 31`, `Apr 30`, `May 31`, and `Jun 30` remain in their exact calendar months. |
| **Invalid & Duplicate Rows** | Rows with unparseable dates, missing/non-numeric/zero amounts, or duplicate `transaction_id` values are quarantined to `data/processed/quarantined_records.csv` with explicit reason codes and summarised in `reports/data_quality_report.pdf`. |
| **Source Traceability** | Every processed transaction retains `source_reference` (`raw_expenses.csv:row_NNN`) for 100% row-level reconciliation. |

---

## 3. Key Performance Indicator (KPI) Definitions

| KPI Name | Formula / Calculation | Grain | Interpretation |
|---|---|---|---|
| **Total Monthly Spend** | $\sum \text{net\_amount} = \sum \text{gross\_expense} - \sum \text{gross\_refund}$ | Calendar Month (`YYYY-MM`) | Net cash outflow in a month after accounting for retained refunds. Must reconcile 100% with valid source CSV rows. |
| **Category Spend** | $\sum \text{net\_amount}$ grouped by `category_name` | Month × Category | Net spending per category (including `Uncategorised`). |
| **Budget Utilisation (%)** | $\left(\frac{\text{Category Monthly Spend}}{\text{Configured Budget Amount}}\right) \times 100$ | Month × Category | Measures how much of a category's monthly budget has been consumed. Values `> 100%` indicate overspend. |
| **Budget Breach Status** | PL/SQL evaluation: `BREACH` if `actual_net_spend > budget_amount` (`breach_flag = 'Y'`); `WARNING` if `>= 85%` of budget; `WITHIN_BUDGET` otherwise; `NO_BUDGET` if unbudgeted (e.g., `Uncategorised`). | Month × Category | Persisted in `BUDGET_BREACH_LOG` by `PR_CHECK_MONTHLY_BUDGETS` for dashboard alerting and auditability. |
| **Uncategorised Spend Share (%)** | $\left(\frac{\sum \text{net\_amount}_{\text{Uncategorised}}}{\text{Total Spend}}\right) \times 100$ | Overall / Month | Tracks categorisation rule coverage and surfaces unmapped merchants for rule refinement. |
| **Refund Recovery Total** | $\sum \text{gross\_amount}$ where `transaction_type = 'REFUND'` | Overall / Month | Total value of retained refund offsets applied against gross expenses. |

---

## 4. Acceptance Criteria Mapping

1. **Monthly totals match source:** Verified automatically in Python (`verify_reconciliation.py`) and SQL (`reconciliation_queries.sql`) across all months (`2026-01` through `2026-06`).
2. **PL/SQL flags budget breaches:** Implemented in `oracle/budget_check_plsql.sql` (`PR_CHECK_MONTHLY_BUDGETS` + `FN_GET_BREACH_STATUS`) and mirrored in Python/SQLite verification tests.
3. **Power BI dashboard completeness:** Designed with monthly spend KPIs, category pie/donut chart, monthly spending trend line, month & category slicers, budget-breach status indicator, and category-to-transaction drill-down.
