-- =============================================================================
-- Project No. 9: Personal Expense Tracker and Budget Dashboard
-- File: oracle/create_tables.sql
-- Purpose: Create Oracle Star Schema tables, constraints, indexes, and views
-- Target RDBMS: Oracle Database 19c / 21c / 23ai / XE
-- =============================================================================

-- Clean up existing objects in dependency order (safe re-run)
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW VW_MONTHLY_SPEND_SUMMARY';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE BUDGET_BREACH_LOG CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE FACT_TRANSACTIONS CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE FACT_BUDGET CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_CATEGORY CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_DATE CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

-- -----------------------------------------------------------------------------
-- 1. Dimension Table: DIM_DATE
-- Grain: One row per calendar date present in the reporting range.
-- Ensures month-end boundary dates (e.g., Jan 31, Feb 28, Mar 31) map cleanly
-- to their exact calendar YYYY-MM without timezone shift.
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_DATE (
    date_key      NUMBER(8)     NOT NULL,
    full_date     DATE          NOT NULL,
    year_num      NUMBER(4)     NOT NULL,
    quarter_num   NUMBER(1)     NOT NULL,
    month_num     NUMBER(2)     NOT NULL,
    year_month    VARCHAR2(7)   NOT NULL,
    month_name    VARCHAR2(15)  NOT NULL,
    day_of_month  NUMBER(2)     NOT NULL,
    is_month_end  CHAR(1)       NOT NULL,
    CONSTRAINT PK_DIM_DATE PRIMARY KEY (date_key),
    CONSTRAINT UQ_DIM_DATE_FULL UNIQUE (full_date),
    CONSTRAINT CHK_DIM_DATE_QUARTER CHECK (quarter_num BETWEEN 1 AND 4),
    CONSTRAINT CHK_DIM_DATE_MONTH CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT CHK_DIM_DATE_MONTH_END CHECK (is_month_end IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 2. Dimension Table: DIM_CATEGORY
-- Grain: One row per expense category (including category_id = 99 Uncategorised).
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_CATEGORY (
    category_id     NUMBER(4)     NOT NULL,
    category_name   VARCHAR2(50)  NOT NULL,
    category_group  VARCHAR2(30)  NOT NULL,
    is_essential    CHAR(1)       NOT NULL,
    CONSTRAINT PK_DIM_CATEGORY PRIMARY KEY (category_id),
    CONSTRAINT UQ_DIM_CATEGORY_NAME UNIQUE (category_name),
    CONSTRAINT CHK_DIM_CATEGORY_ESS CHECK (is_essential IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 3. Budget Fact Table: FACT_BUDGET
-- Grain: Monthly budget target per category (year_month x category_id).
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_BUDGET (
    budget_id      NUMBER(6)     NOT NULL,
    year_month     VARCHAR2(7)   NOT NULL,
    category_id    NUMBER(4)     NOT NULL,
    budget_amount  NUMBER(12,2)  NOT NULL,
    CONSTRAINT PK_FACT_BUDGET PRIMARY KEY (budget_id),
    CONSTRAINT FK_BUDGET_CAT FOREIGN KEY (category_id) REFERENCES DIM_CATEGORY (category_id),
    CONSTRAINT UQ_BUDGET_MONTH_CAT UNIQUE (year_month, category_id),
    CONSTRAINT CHK_BUDGET_AMT CHECK (budget_amount >= 0)
);

-- -----------------------------------------------------------------------------
-- 4. Fact Table: FACT_TRANSACTIONS
-- Grain: One row per validated expense or refund transaction.
-- Sign Convention:
--   EXPENSE -> net_amount = +gross_amount
--   REFUND  -> net_amount = -gross_amount
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_TRANSACTIONS (
    transaction_id    VARCHAR2(32)   NOT NULL,
    date_key          NUMBER(8)      NOT NULL,
    category_id       NUMBER(4)      NOT NULL,
    description_raw   VARCHAR2(200)  NOT NULL,
    description_clean VARCHAR2(200)  NOT NULL,
    transaction_type  VARCHAR2(10)   NOT NULL,
    gross_amount      NUMBER(12,2)   NOT NULL,
    net_amount        NUMBER(12,2)   NOT NULL,
    source_reference  VARCHAR2(100)  NOT NULL,
    is_uncategorised  CHAR(1)        NOT NULL,
    loaded_at         TIMESTAMP      DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT PK_FACT_TRANSACTIONS PRIMARY KEY (transaction_id),
    CONSTRAINT FK_TXN_DATE FOREIGN KEY (date_key) REFERENCES DIM_DATE (date_key),
    CONSTRAINT FK_TXN_CATEGORY FOREIGN KEY (category_id) REFERENCES DIM_CATEGORY (category_id),
    CONSTRAINT CHK_TXN_TYPE CHECK (transaction_type IN ('EXPENSE', 'REFUND')),
    CONSTRAINT CHK_TXN_GROSS CHECK (gross_amount > 0),
    CONSTRAINT CHK_TXN_NET_SIGN CHECK (
        (transaction_type = 'EXPENSE' AND net_amount = gross_amount) OR
        (transaction_type = 'REFUND'  AND net_amount = -gross_amount)
    ),
    CONSTRAINT CHK_TXN_UNCAT CHECK (is_uncategorised IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 5. Output Table: BUDGET_BREACH_LOG
-- Populated by PL/SQL procedure PR_CHECK_MONTHLY_BUDGETS.
-- -----------------------------------------------------------------------------
CREATE TABLE BUDGET_BREACH_LOG (
    breach_id         NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    year_month        VARCHAR2(7)   NOT NULL,
    category_id       NUMBER(4)     NOT NULL,
    category_name     VARCHAR2(50)  NOT NULL,
    actual_net_spend  NUMBER(12,2)  NOT NULL,
    budget_amount     NUMBER(12,2)  NOT NULL,
    variance_amount   NUMBER(12,2)  NOT NULL,
    utilisation_pct   NUMBER(8,2)   NOT NULL,
    breach_flag       CHAR(1)       NOT NULL,
    status_label      VARCHAR2(20)  NOT NULL,
    checked_at        TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT FK_BREACH_CAT FOREIGN KEY (category_id) REFERENCES DIM_CATEGORY (category_id),
    CONSTRAINT UQ_BREACH_MONTH_CAT UNIQUE (year_month, category_id),
    CONSTRAINT CHK_BREACH_FLAG CHECK (breach_flag IN ('Y', 'N')),
    CONSTRAINT CHK_BREACH_STATUS CHECK (status_label IN ('BREACH', 'WARNING', 'WITHIN_BUDGET', 'NO_BUDGET'))
);

-- Indexes for analytical queries and Power BI DirectQuery / Import performance
CREATE INDEX IDX_FACT_TXN_DATE ON FACT_TRANSACTIONS (date_key);
CREATE INDEX IDX_FACT_TXN_CAT  ON FACT_TRANSACTIONS (category_id);
CREATE INDEX IDX_BREACH_MONTH  ON BUDGET_BREACH_LOG (year_month);

-- -----------------------------------------------------------------------------
-- 6. Reporting View: VW_MONTHLY_SPEND_SUMMARY
-- Unified Power BI & analyst view combining spend, budget, and PL/SQL flags.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_MONTHLY_SPEND_SUMMARY AS
SELECT
    d.year_month,
    d.year_num,
    d.quarter_num,
    d.month_num,
    d.month_name,
    c.category_id,
    c.category_name,
    c.category_group,
    c.is_essential,
    COUNT(f.transaction_id) AS transaction_count,
    SUM(CASE WHEN f.transaction_type = 'EXPENSE' THEN f.gross_amount ELSE 0 END) AS gross_expense_total,
    SUM(CASE WHEN f.transaction_type = 'REFUND'  THEN f.gross_amount ELSE 0 END) AS refund_total,
    SUM(f.net_amount) AS net_spend,
    NVL(b.budget_amount, 0) AS budget_amount,
    NVL(l.utilisation_pct, 0) AS utilisation_pct,
    NVL(l.breach_flag, 'N') AS breach_flag,
    NVL(l.status_label, 'NO_BUDGET') AS status_label
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE d      ON f.date_key = d.date_key
JOIN DIM_CATEGORY c  ON f.category_id = c.category_id
LEFT JOIN FACT_BUDGET b
    ON b.year_month = d.year_month AND b.category_id = c.category_id
LEFT JOIN BUDGET_BREACH_LOG l
    ON l.year_month = d.year_month AND l.category_id = c.category_id
GROUP BY
    d.year_month,
    d.year_num,
    d.quarter_num,
    d.month_num,
    d.month_name,
    c.category_id,
    c.category_name,
    c.category_group,
    c.is_essential,
    b.budget_amount,
    l.utilisation_pct,
    l.breach_flag,
    l.status_label;
