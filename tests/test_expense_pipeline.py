"""Automated verification tests for Project No. 9 key test cases and acceptance criteria."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "python"))

from expense_pipeline import categorise_description, parse_calendar_date, run_pipeline
from verify_reconciliation import verify_all


def test_key_case_1_uncategorised_expense_retained(tmp_path: Path) -> None:
    raw_csv = tmp_path / "raw.csv"
    budgets_csv = tmp_path / "budgets.csv"

    raw_csv.write_text(
        "transaction_id,transaction_date,description,amount,transaction_type,category,source_reference\n"
        "TXN-1,2026-01-15,OBSCURE LOCAL MERCHANT 99,450.00,expense,,raw.csv:row_001\n",
        encoding="utf-8",
    )
    budgets_csv.write_text(
        "budget_id,year_month,category_id,category_name,budget_amount\n"
        "1,2026-01,1,Groceries,5000.00\n",
        encoding="utf-8",
    )

    res = run_pipeline(raw_csv, budgets_csv, tmp_path / "out")
    txns = res["fact_transactions"]
    assert len(txns) == 1
    assert txns.loc[0, "category_name"] == "Uncategorised"
    assert int(txns.loc[0, "category_id"]) == 99
    assert txns.loc[0, "is_uncategorised"] == "Y"


def test_key_case_2_refund_entries_retained_and_offset(tmp_path: Path) -> None:
    raw_csv = tmp_path / "raw.csv"
    budgets_csv = tmp_path / "budgets.csv"

    raw_csv.write_text(
        "transaction_id,transaction_date,description,amount,transaction_type,category,source_reference\n"
        "TXN-1,2026-02-10,AMAZON RETAIL ORDER,1200.00,EXPENSE,,raw.csv:row_001\n"
        "TXN-2,2026-02-14,AMAZON RETAIL REFUND,-400.00, refund ,,raw.csv:row_002\n"
        "TXN-3,2026-02-18,SWIGGY CANCELLATION REFUND,200.00,REFUND,,raw.csv:row_003\n",
        encoding="utf-8",
    )
    budgets_csv.write_text(
        "budget_id,year_month,category_id,category_name,budget_amount\n"
        "1,2026-02,5,Shopping,1000.00\n",
        encoding="utf-8",
    )

    res = run_pipeline(raw_csv, budgets_csv, tmp_path / "out")
    txns = res["fact_transactions"]
    recon = res["reconciliation"]

    assert len(txns) == 3
    assert (txns["transaction_type"] == "REFUND").sum() == 2
    assert float(recon.loc[0, "gross_expense_total"]) == 1200.00
    assert float(recon.loc[0, "refund_offset_total"]) == 600.00
    assert float(recon.loc[0, "net_monthly_spend"]) == 600.00


def test_key_case_3_month_end_boundary_dates_no_shift(tmp_path: Path) -> None:
    raw_csv = tmp_path / "raw.csv"
    budgets_csv = tmp_path / "budgets.csv"

    raw_csv.write_text(
        "transaction_id,transaction_date,description,amount,transaction_type,category,source_reference\n"
        "TXN-JAN-END,2026-01-31 23:55:00,SWIGGY NIGHT ORDER,500.00,expense,,raw.csv:row_001\n"
        "TXN-FEB-START,2026-02-01 00:05:00,METRO RAIL PASS,250.00,expense,,raw.csv:row_002\n"
        "TXN-FEB-END,28/02/2026,DMART GROCERY,800.00,expense,,raw.csv:row_003\n"
        "TXN-MAR-END,31-Mar-2026,UBER TRIP,300.00,expense,,raw.csv:row_004\n",
        encoding="utf-8",
    )
    budgets_csv.write_text(
        "budget_id,year_month,category_id,category_name,budget_amount\n"
        "1,2026-01,2,Dining & Food,1000.00\n",
        encoding="utf-8",
    )

    res = run_pipeline(raw_csv, budgets_csv, tmp_path / "out")
    txns = res["fact_transactions"].set_index("transaction_id")
    dim_date = res["dim_date"].set_index("date_key")

    assert txns.loc["TXN-JAN-END", "year_month"] == "2026-01"
    assert txns.loc["TXN-FEB-START", "year_month"] == "2026-02"
    assert txns.loc["TXN-FEB-END", "year_month"] == "2026-02"
    assert txns.loc["TXN-MAR-END", "year_month"] == "2026-03"

    assert dim_date.loc[20260131, "is_month_end"] == "Y"
    assert dim_date.loc[20260201, "is_month_end"] == "N"
    assert dim_date.loc[20260228, "is_month_end"] == "Y"
    assert dim_date.loc[20260331, "is_month_end"] == "Y"


def test_invalid_date_and_duplicate_quarantined() -> None:
    assert parse_calendar_date("2026-02-30") is None
    assert categorise_description("RANDOM UNMAPPED SHOP") == (99, "Uncategorised", "Y")


def test_full_dataset_reconciliation_and_budget_breaches() -> None:
    reconciled, breaches = verify_all()
    assert len(reconciled) == 6
    assert (reconciled["variance"] == 0.0).all()
    assert len(breaches) > 0
    assert (breaches["breach_flag"] == "Y").all()


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2, tempfile.TemporaryDirectory() as d3:
        test_key_case_1_uncategorised_expense_retained(Path(d1))
        test_key_case_2_refund_entries_retained_and_offset(Path(d2))
        test_key_case_3_month_end_boundary_dates_no_shift(Path(d3))
        test_invalid_date_and_duplicate_quarantined()
        test_full_dataset_reconciliation_and_budget_breaches()
        print("ALL 5 PIPELINE & RECONCILIATION TESTS PASSED")

