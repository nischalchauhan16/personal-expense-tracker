-- =============================================================================
-- Project No. 9: Personal Expense Tracker and Budget Dashboard
-- File: oracle/reconciliation_queries.sql
-- Purpose: Monthly source-to-Oracle reconciliation, refund audit,
--          uncategorised tracking, and month-end boundary verification.
-- =============================================================================

-- 1. Monthly Spend & Refund Reconciliation Summary
SELECT
    d.year_month,
    COUNT(f.transaction_id) AS valid_txn_count,
    SUM(CASE WHEN f.transaction_type = 'EXPENSE' THEN 1 ELSE 0 END) AS expense_count,
    SUM(CASE WHEN f.transaction_type = 'REFUND'  THEN 1 ELSE 0 END) AS refund_count,
    SUM(CASE WHEN f.is_uncategorised = 'Y'       THEN 1 ELSE 0 END) AS uncategorised_count,
    ROUND(SUM(CASE WHEN f.transaction_type = 'EXPENSE' THEN f.gross_amount ELSE 0 END), 2) AS gross_expense_total,
    ROUND(SUM(CASE WHEN f.transaction_type = 'REFUND'  THEN f.gross_amount ELSE 0 END), 2) AS refund_offset_total,
    ROUND(SUM(f.net_amount), 2) AS net_monthly_spend
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- 2. Month-End Boundary Date Verification (Ensure no date shifting/leakage)
SELECT
    d.year_month,
    TO_CHAR(d.full_date, 'YYYY-MM-DD') AS calendar_date,
    d.is_month_end,
    f.transaction_id,
    f.description_clean,
    f.transaction_type,
    f.net_amount,
    f.source_reference
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE d ON f.date_key = d.date_key
WHERE d.is_month_end = 'Y'
   OR d.day_of_month = 1
ORDER BY d.full_date, f.transaction_id;

-- 3. Uncategorised Transactions Retained for Review
SELECT
    d.year_month,
    TO_CHAR(d.full_date, 'YYYY-MM-DD') AS calendar_date,
    f.transaction_id,
    f.description_raw,
    f.transaction_type,
    f.net_amount,
    f.source_reference
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE d ON f.date_key = d.date_key
JOIN DIM_CATEGORY c ON f.category_id = c.category_id
WHERE c.category_name = 'Uncategorised'
ORDER BY d.full_date, f.transaction_id;

-- 4. Overall Budget Health Summary by Month
SELECT
    l.year_month,
    COUNT(*) AS categories_evaluated,
    SUM(CASE WHEN l.breach_flag = 'Y' THEN 1 ELSE 0 END) AS breach_count,
    SUM(CASE WHEN l.status_label = 'WARNING' THEN 1 ELSE 0 END) AS warning_count,
    ROUND(SUM(l.actual_net_spend), 2) AS total_actual_spend,
    ROUND(SUM(l.budget_amount), 2) AS total_configured_budget
FROM BUDGET_BREACH_LOG l
GROUP BY l.year_month
ORDER BY l.year_month;
