-- =============================================================================
-- Project No. 9: Personal Expense Tracker and Budget Dashboard
-- File: oracle/budget_check_plsql.sql
-- Purpose: PL/SQL function and procedure to evaluate monthly category spend
--          against configured budgets and persist breach flags.
-- =============================================================================

SET SERVEROUTPUT ON SIZE UNLIMITED;

-- -----------------------------------------------------------------------------
-- Function: FN_GET_BREACH_STATUS
-- Returns standardised budget health status for a given actual vs budget.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION FN_GET_BREACH_STATUS (
    p_actual IN NUMBER,
    p_budget IN NUMBER
) RETURN VARCHAR2
IS
    v_util NUMBER(10,2);
BEGIN
    IF p_budget IS NULL OR p_budget <= 0 THEN
        RETURN 'NO_BUDGET';
    END IF;

    v_util := (p_actual / p_budget) * 100;

    IF p_actual > p_budget THEN
        RETURN 'BREACH';
    ELSIF v_util >= 85 THEN
        RETURN 'WARNING';
    ELSE
        RETURN 'WITHIN_BUDGET';
    END IF;
END FN_GET_BREACH_STATUS;
/

-- -----------------------------------------------------------------------------
-- Procedure: PR_CHECK_MONTHLY_BUDGETS
-- Parameters:
--   p_year_month : Optional 'YYYY-MM' filter. Pass NULL to evaluate all months.
-- Behaviour:
--   1. Deletes existing BUDGET_BREACH_LOG rows for the target scope (idempotent).
--   2. Aggregates net spend from FACT_TRANSACTIONS x DIM_DATE x DIM_CATEGORY.
--   3. Compares actual_net_spend with FACT_BUDGET and computes variance/util%.
--   4. Flags breach_flag = 'Y' when actual_net_spend > budget_amount (> 0).
--   5. Logs breach summary via DBMS_OUTPUT.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE PR_CHECK_MONTHLY_BUDGETS (
    p_year_month IN VARCHAR2 DEFAULT NULL
)
IS
    v_breach_count  NUMBER := 0;
    v_total_checked NUMBER := 0;

    CURSOR c_spend_vs_budget IS
        WITH monthly_cat_spend AS (
            SELECT
                d.year_month,
                f.category_id,
                SUM(f.net_amount) AS actual_net_spend
            FROM FACT_TRANSACTIONS f
            JOIN DIM_DATE d ON f.date_key = d.date_key
            WHERE (p_year_month IS NULL OR d.year_month = p_year_month)
            GROUP BY d.year_month, f.category_id
        ),
        combined_scope AS (
            SELECT
                COALESCE(b.year_month, s.year_month) AS year_month,
                COALESCE(b.category_id, s.category_id) AS category_id,
                NVL(s.actual_net_spend, 0) AS actual_net_spend,
                NVL(b.budget_amount, 0) AS budget_amount
            FROM FACT_BUDGET b
            FULL OUTER JOIN monthly_cat_spend s
                ON b.year_month = s.year_month
               AND b.category_id = s.category_id
            WHERE (p_year_month IS NULL OR COALESCE(b.year_month, s.year_month) = p_year_month)
        )
        SELECT
            cs.year_month,
            cs.category_id,
            c.category_name,
            cs.actual_net_spend,
            cs.budget_amount,
            (cs.actual_net_spend - cs.budget_amount) AS variance_amount,
            CASE
                WHEN cs.budget_amount > 0 THEN ROUND((cs.actual_net_spend / cs.budget_amount) * 100, 2)
                ELSE 0
            END AS utilisation_pct,
            CASE
                WHEN cs.budget_amount > 0 AND cs.actual_net_spend > cs.budget_amount THEN 'Y'
                ELSE 'N'
            END AS breach_flag,
            FN_GET_BREACH_STATUS(cs.actual_net_spend, cs.budget_amount) AS status_label
        FROM combined_scope cs
        JOIN DIM_CATEGORY c ON c.category_id = cs.category_id
        ORDER BY cs.year_month, cs.category_id;
BEGIN
    IF p_year_month IS NULL THEN
        DELETE FROM BUDGET_BREACH_LOG;
    ELSE
        DELETE FROM BUDGET_BREACH_LOG WHERE year_month = p_year_month;
    END IF;

    FOR rec IN c_spend_vs_budget LOOP
        INSERT INTO BUDGET_BREACH_LOG (
            year_month,
            category_id,
            category_name,
            actual_net_spend,
            budget_amount,
            variance_amount,
            utilisation_pct,
            breach_flag,
            status_label
        ) VALUES (
            rec.year_month,
            rec.category_id,
            rec.category_name,
            rec.actual_net_spend,
            rec.budget_amount,
            rec.variance_amount,
            rec.utilisation_pct,
            rec.breach_flag,
            rec.status_label
        );

        v_total_checked := v_total_checked + 1;

        IF rec.breach_flag = 'Y' THEN
            v_breach_count := v_breach_count + 1;
            DBMS_OUTPUT.PUT_LINE(
                '[BREACH] ' || rec.year_month ||
                ' | ' || RPAD(rec.category_name, 16) ||
                ' | Actual: ' || TO_CHAR(rec.actual_net_spend, '999,990.00') ||
                ' | Budget: ' || TO_CHAR(rec.budget_amount, '999,990.00') ||
                ' | Util: ' || TO_CHAR(rec.utilisation_pct, '990.00') || '%'
            );
        END IF;
    END LOOP;

    COMMIT;

    DBMS_OUTPUT.PUT_LINE('------------------------------------------------------------------');
    DBMS_OUTPUT.PUT_LINE(
        'Budget check completed. Rows evaluated: ' || v_total_checked ||
        ' | Breaches flagged: ' || v_breach_count
    );
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR in PR_CHECK_MONTHLY_BUDGETS: ' || SQLERRM);
        RAISE;
END PR_CHECK_MONTHLY_BUDGETS;
/

-- Execute budget validation across all loaded months
BEGIN
    PR_CHECK_MONTHLY_BUDGETS(NULL);
END;
/

-- Inspect flagged budget breaches
SELECT
    year_month,
    category_name,
    actual_net_spend,
    budget_amount,
    variance_amount,
    utilisation_pct,
    breach_flag,
    status_label
FROM BUDGET_BREACH_LOG
WHERE breach_flag = 'Y'
ORDER BY year_month, variance_amount DESC;
