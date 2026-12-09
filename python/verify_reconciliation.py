"""Reconcile source CSV totals against processed Python outputs and a SQLite star-schema mirror.

Since live Oracle XE/Enterprise may not be running in every evaluator's local
environment, this script builds an identical relational star-schema mirror in
SQLite, executes the exact SQL aggregation and budget-breach rules, and verifies
zero variance between Source CSV, Python processed tables, and SQL queries.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from expense_pipeline import parse_amount, parse_calendar_date

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def verify_all() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw_df = pd.read_csv(RAW_DIR / "raw_expenses.csv", dtype=str, keep_default_na=False)
    fact_txn = pd.read_csv(PROCESSED_DIR / "fact_transactions.csv")
    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    dim_cat = pd.read_csv(PROCESSED_DIR / "dim_category.csv")
    fact_budget = pd.read_csv(PROCESSED_DIR / "fact_budget.csv")
    quarantined = pd.read_csv(PROCESSED_DIR / "quarantined_records.csv")

    # 1. Independently compute expected monthly net totals from raw CSV (excluding quarantined refs)
    quarantined_refs = set(quarantined["source_reference"].astype(str))
    raw_valid_rows = []
    for _, row in raw_df.iterrows():
        src_ref = str(row["source_reference"]).strip()
        if src_ref in quarantined_refs:
            continue
        d = parse_calendar_date(row["transaction_date"])
        amt = parse_amount(row["amount"])
        t_type = str(row["transaction_type"]).strip().upper()
        assert d is not None and amt is not None and t_type in ("EXPENSE", "REFUND"), f"Unexpected invalid row {src_ref}"
        net = round(abs(amt), 2) if t_type == "EXPENSE" else -round(abs(amt), 2)
        raw_valid_rows.append({"year_month": d.strftime("%Y-%m"), "net_amount": net})

    src_monthly = (
        pd.DataFrame(raw_valid_rows)
        .groupby("year_month", as_index=False)["net_amount"]
        .sum()
        .rename(columns={"net_amount": "source_net_spend"})
    )

    # 2. Load Star Schema into SQLite mirror and run SQL reconciliation + budget check
    conn = sqlite3.connect(":memory:")
    dim_date.to_sql("DIM_DATE", conn, index=False)
    dim_cat.to_sql("DIM_CATEGORY", conn, index=False)
    fact_budget.to_sql("FACT_BUDGET", conn, index=False)
    fact_txn.to_sql("FACT_TRANSACTIONS", conn, index=False)

    sql_monthly = pd.read_sql_query(
        """
        SELECT
            d.year_month,
            COUNT(f.transaction_id) AS sql_txn_count,
            ROUND(SUM(CASE WHEN f.transaction_type = 'EXPENSE' THEN f.gross_amount ELSE 0 END), 2) AS sql_gross_expense,
            ROUND(SUM(CASE WHEN f.transaction_type = 'REFUND'  THEN f.gross_amount ELSE 0 END), 2) AS sql_refund_total,
            ROUND(SUM(f.net_amount), 2) AS sql_net_spend
        FROM FACT_TRANSACTIONS f
        JOIN DIM_DATE d ON f.date_key = d.date_key
        GROUP BY d.year_month
        ORDER BY d.year_month
        """,
        conn,
    )

    sql_breaches = pd.read_sql_query(
        """
        WITH monthly_cat AS (
            SELECT
                d.year_month,
                f.category_id,
                ROUND(SUM(f.net_amount), 2) AS actual_net_spend
            FROM FACT_TRANSACTIONS f
            JOIN DIM_DATE d ON f.date_key = d.date_key
            GROUP BY d.year_month, f.category_id
        )
        SELECT
            b.year_month,
            c.category_name,
            COALESCE(m.actual_net_spend, 0.0) AS actual_net_spend,
            b.budget_amount,
            ROUND(COALESCE(m.actual_net_spend, 0.0) - b.budget_amount, 2) AS variance_amount,
            ROUND((COALESCE(m.actual_net_spend, 0.0) / b.budget_amount) * 100.0, 2) AS utilisation_pct,
            CASE WHEN COALESCE(m.actual_net_spend, 0.0) > b.budget_amount THEN 'Y' ELSE 'N' END AS breach_flag
        FROM FACT_BUDGET b
        JOIN DIM_CATEGORY c ON b.category_id = c.category_id
        LEFT JOIN monthly_cat m ON b.year_month = m.year_month AND b.category_id = m.category_id
        WHERE COALESCE(m.actual_net_spend, 0.0) > b.budget_amount
        ORDER BY b.year_month, variance_amount DESC
        """,
        conn,
    )
    conn.close()

    reconciled = pd.merge(src_monthly, sql_monthly, on="year_month", how="outer")
    reconciled["source_net_spend"] = reconciled["source_net_spend"].round(2)
    reconciled["variance"] = (reconciled["source_net_spend"] - reconciled["sql_net_spend"]).round(2)

    assert (reconciled["variance"] == 0.0).all(), f"Reconciliation mismatch detected!\n{reconciled}"
    assert len(fact_txn) + len(quarantined) == len(raw_df), "Row count conservation failed!"

    print("=== MONTHLY SOURCE-TO-SQL RECONCILIATION (PASS) ===")
    print(reconciled.to_string(index=False))
    print("\n=== SQL BUDGET BREACHES DETECTED ===")
    print(sql_breaches.to_string(index=False))

    return reconciled, sql_breaches


if __name__ == "__main__":
    verify_all()
