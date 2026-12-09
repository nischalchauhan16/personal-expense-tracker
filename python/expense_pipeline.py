"""Python ETL, cleaning, categorisation, and Oracle SQL seed generator.

Implements Project No. 9 business rules:
1. Strict calendar date parsing without UTC shifting (month-end boundary safe).
2. Deterministic merchant keyword categorisation; unmapped rows retained as
   'Uncategorised' (category_id = 99).
3. Consistent refund sign convention:
     - EXPENSE -> net_amount = +gross_amount
     - REFUND  -> net_amount = -gross_amount
4. Invalid/duplicate records are quarantined (never silently dropped) with
   explicit reason codes and full source_reference traceability.
5. Generates processed Star Schema CSVs + oracle/load_data.sql.
"""

from __future__ import annotations

import calendar
import re
from datetime import datetime
from pathlib import Path
from typing import Tuple

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
ORACLE_DIR = ROOT_DIR / "oracle"

DIM_CATEGORY_ROWS = [
    (1, "Groceries", "Essentials", "Y"),
    (2, "Dining & Food", "Lifestyle", "N"),
    (3, "Transport", "Essentials", "Y"),
    (4, "Utilities", "Essentials", "Y"),
    (5, "Shopping", "Lifestyle", "N"),
    (6, "Healthcare", "Health", "Y"),
    (7, "Entertainment", "Lifestyle", "N"),
    (8, "Subscriptions", "Lifestyle", "N"),
    (99, "Uncategorised", "Unmapped", "N"),
]

CATEGORY_KEYWORDS: list[tuple[int, str, tuple[str, ...]]] = [
    (1, "Groceries", ("BIGBASKET", "DMART", "BLINKIT", "RELIANCE SMART", "GROCERY", "SUPERMARKET")),
    (2, "Dining & Food", ("SWIGGY", "ZOMATO", "STARBUCKS", "CAFE", "DINNER", "RESTAURANT")),
    (3, "Transport", ("UBER", "OLA", "METRO RAIL", "FUEL", "HPCL", "PETROL")),
    (4, "Utilities", ("BESCOM", "ELECTRICITY", "AIRTEL", "BROADBAND", "GAS", "INDANE", "JIO")),
    (5, "Shopping", ("AMAZON", "FLIPKART", "MYNTRA", "DECATHLON", "APPAREL", "RETAIL")),
    (6, "Healthcare", ("APOLLO", "PHARMACY", "1MG", "MEDICINE", "CLINIC", "HEALTH")),
    (7, "Entertainment", ("PVR", "CINEMA", "BOOKMYSHOW", "EVENT", "BOWLING")),
    (8, "Subscriptions", ("NETFLIX", "SPOTIFY", "YOUTUBE", "ICLOUD", "SUBSCRIPTION")),
]

DATE_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d-%b-%Y",
)


def parse_calendar_date(raw_value: str) -> datetime.date | None:
    """Parse mixed CSV date formats strictly as a calendar date (no TZ shift)."""
    if raw_value is None:
        return None
    text = str(raw_value).strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount(raw_value: str) -> float | None:
    """Parse currency string (allowing commas/whitespace); return float or None."""
    if raw_value is None:
        return None
    text = str(raw_value).strip().replace(",", "")
    if not text:
        return None
    try:
        val = float(text)
        return val
    except ValueError:
        return None


def clean_description(raw_desc: str) -> str:
    """Normalize whitespace and uppercase merchant description."""
    if raw_desc is None:
        return ""
    return re.sub(r"\s+", " ", str(raw_desc).strip()).upper()


def categorise_description(desc_clean: str) -> Tuple[int, str, str]:
    """Assign category_id, category_name, is_uncategorised ('Y'/'N')."""
    for cat_id, cat_name, keywords in CATEGORY_KEYWORDS:
        if any(kw in desc_clean for kw in keywords):
            return cat_id, cat_name, "N"
    return 99, "Uncategorised", "Y"


def _sql_escape(value: str) -> str:
    return str(value).replace("'", "''")


def write_oracle_load_script(
    dim_date_df: pd.DataFrame,
    dim_cat_df: pd.DataFrame,
    fact_budget_df: pd.DataFrame,
    fact_txn_df: pd.DataFrame,
) -> Path:
    """Generate deterministic oracle/load_data.sql for Oracle SQL*Plus / SQL Developer."""
    ORACLE_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ORACLE_DIR / "load_data.sql"

    lines: list[str] = [
        "-- =============================================================================",
        "-- Project No. 9: Personal Expense Tracker and Budget Dashboard",
        "-- File: oracle/load_data.sql",
        "-- Purpose: Populate Star Schema tables from Python-cleaned dataset",
        "-- Generated automatically by python/expense_pipeline.py",
        "-- =============================================================================",
        "",
        "SET DEFINE OFF;",
        "",
        "-- Clear tables in child-to-parent order for idempotent reload",
        "DELETE FROM BUDGET_BREACH_LOG;",
        "DELETE FROM FACT_TRANSACTIONS;",
        "DELETE FROM FACT_BUDGET;",
        "DELETE FROM DIM_DATE;",
        "DELETE FROM DIM_CATEGORY;",
        "",
        "-- 1. Load DIM_CATEGORY",
    ]

    for _, row in dim_cat_df.iterrows():
        lines.append(
            "INSERT INTO DIM_CATEGORY (category_id, category_name, category_group, is_essential) "
            f"VALUES ({int(row['category_id'])}, '{_sql_escape(row['category_name'])}', "
            f"'{_sql_escape(row['category_group'])}', '{row['is_essential']}');"
        )

    lines.append("")
    lines.append("-- 2. Load DIM_DATE")
    for _, row in dim_date_df.iterrows():
        lines.append(
            "INSERT INTO DIM_DATE (date_key, full_date, year_num, quarter_num, month_num, "
            "year_month, month_name, day_of_month, is_month_end) VALUES ("
            f"{int(row['date_key'])}, DATE '{row['full_date']}', {int(row['year_num'])}, "
            f"{int(row['quarter_num'])}, {int(row['month_num'])}, '{row['year_month']}', "
            f"'{_sql_escape(row['month_name'])}', {int(row['day_of_month'])}, '{row['is_month_end']}');"
        )

    lines.append("")
    lines.append("-- 3. Load FACT_BUDGET")
    for _, row in fact_budget_df.iterrows():
        lines.append(
            "INSERT INTO FACT_BUDGET (budget_id, year_month, category_id, budget_amount) VALUES ("
            f"{int(row['budget_id'])}, '{row['year_month']}', {int(row['category_id'])}, "
            f"{float(row['budget_amount']):.2f});"
        )

    lines.append("")
    lines.append("-- 4. Load FACT_TRANSACTIONS")
    for _, row in fact_txn_df.iterrows():
        lines.append(
            "INSERT INTO FACT_TRANSACTIONS (transaction_id, date_key, category_id, description_raw, "
            "description_clean, transaction_type, gross_amount, net_amount, source_reference, is_uncategorised) VALUES ("
            f"'{_sql_escape(row['transaction_id'])}', {int(row['date_key'])}, {int(row['category_id'])}, "
            f"'{_sql_escape(row['description_raw'])}', '{_sql_escape(row['description_clean'])}', "
            f"'{row['transaction_type']}', {float(row['gross_amount']):.2f}, {float(row['net_amount']):.2f}, "
            f"'{_sql_escape(row['source_reference'])}', '{row['is_uncategorised']}');"
        )

    lines.append("")
    lines.append("COMMIT;")
    lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def run_pipeline(
    raw_expenses_path: Path | None = None,
    raw_budgets_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Execute full cleaning, categorisation, reconciliation, and budget check."""
    raw_expenses_path = raw_expenses_path or (RAW_DIR / "raw_expenses.csv")
    raw_budgets_path = raw_budgets_path or (RAW_DIR / "monthly_budgets.csv")
    output_dir = output_dir or PROCESSED_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_expenses_path, dtype=str, keep_default_na=False)
    budgets_df = pd.read_csv(raw_budgets_path)

    seen_ids: set[str] = set()
    valid_records: list[dict] = []
    quarantined_records: list[dict] = []

    for _, row in raw_df.iterrows():
        tid = str(row.get("transaction_id", "")).strip()
        raw_date = row.get("transaction_date", "")
        raw_desc = row.get("description", "")
        raw_amt = row.get("amount", "")
        raw_type = str(row.get("transaction_type", "")).strip().upper()
        src_ref = str(row.get("source_reference", "")).strip()

        reasons: list[str] = []
        if not tid:
            reasons.append("MISSING_TRANSACTION_ID")
        elif tid in seen_ids:
            reasons.append("DUPLICATE_TRANSACTION_ID")

        parsed_date = parse_calendar_date(raw_date)
        if parsed_date is None:
            reasons.append("INVALID_DATE")

        parsed_amt = parse_amount(raw_amt)
        if parsed_amt is None:
            reasons.append("INVALID_OR_MISSING_AMOUNT")
        elif abs(parsed_amt) == 0:
            reasons.append("ZERO_AMOUNT")

        if raw_type not in ("EXPENSE", "REFUND"):
            reasons.append("INVALID_TRANSACTION_TYPE")

        desc_clean = clean_description(raw_desc)
        if not desc_clean:
            reasons.append("MISSING_DESCRIPTION")

        if reasons:
            quarantined_records.append({
                "transaction_id": tid,
                "transaction_date_raw": raw_date,
                "description_raw": raw_desc,
                "amount_raw": raw_amt,
                "transaction_type_raw": raw_type,
                "source_reference": src_ref,
                "quarantine_reason": "; ".join(reasons),
            })
            continue

        seen_ids.add(tid)
        assert parsed_date is not None and parsed_amt is not None

        gross_amount = round(abs(parsed_amt), 2)
        net_amount = gross_amount if raw_type == "EXPENSE" else -gross_amount

        cat_id, cat_name, is_uncat = categorise_description(desc_clean)
        date_key = int(parsed_date.strftime("%Y%m%d"))
        year_month = parsed_date.strftime("%Y-%m")

        valid_records.append({
            "transaction_id": tid,
            "date_key": date_key,
            "full_date": parsed_date.isoformat(),
            "year_month": year_month,
            "category_id": cat_id,
            "category_name": cat_name,
            "description_raw": str(raw_desc).strip(),
            "description_clean": desc_clean,
            "transaction_type": raw_type,
            "gross_amount": gross_amount,
            "net_amount": net_amount,
            "source_reference": src_ref,
            "is_uncategorised": is_uncat,
        })

    fact_txn_df = pd.DataFrame(valid_records).sort_values(["date_key", "transaction_id"]).reset_index(drop=True)
    quarantine_df = pd.DataFrame(quarantined_records)

    # Build DIM_CATEGORY
    dim_cat_df = pd.DataFrame(
        DIM_CATEGORY_ROWS,
        columns=["category_id", "category_name", "category_group", "is_essential"],
    )

    # Build DIM_DATE from all distinct calendar dates present in valid transactions
    unique_dates = sorted(fact_txn_df["full_date"].unique())
    dim_date_rows = []
    for iso_d in unique_dates:
        d_obj = datetime.strptime(iso_d, "%Y-%m-%d").date()
        last_dom = calendar.monthrange(d_obj.year, d_obj.month)[1]
        dim_date_rows.append({
            "date_key": int(d_obj.strftime("%Y%m%d")),
            "full_date": iso_d,
            "year_num": d_obj.year,
            "quarter_num": (d_obj.month - 1) // 3 + 1,
            "month_num": d_obj.month,
            "year_month": d_obj.strftime("%Y-%m"),
            "month_name": d_obj.strftime("%B"),
            "day_of_month": d_obj.day,
            "is_month_end": "Y" if d_obj.day == last_dom else "N",
        })
    dim_date_df = pd.DataFrame(dim_date_rows)

    # Fact Budget
    fact_budget_df = budgets_df[["budget_id", "year_month", "category_id", "budget_amount"]].copy()

    # Budget Breach Summary (Python mirror of PL/SQL PR_CHECK_MONTHLY_BUDGETS)
    monthly_cat = (
        fact_txn_df.groupby(["year_month", "category_id", "category_name"], as_index=False)["net_amount"]
        .sum()
        .rename(columns={"net_amount": "actual_net_spend"})
    )
    budget_merged = pd.merge(
        budgets_df[["year_month", "category_id", "category_name", "budget_amount"]],
        monthly_cat,
        on=["year_month", "category_id", "category_name"],
        how="outer",
    )
    budget_merged["actual_net_spend"] = budget_merged["actual_net_spend"].fillna(0.0).round(2)
    budget_merged["budget_amount"] = budget_merged["budget_amount"].fillna(0.0).round(2)
    budget_merged["variance_amount"] = (budget_merged["actual_net_spend"] - budget_merged["budget_amount"]).round(2)
    budget_merged["utilisation_pct"] = budget_merged.apply(
        lambda r: round((r["actual_net_spend"] / r["budget_amount"]) * 100, 2) if r["budget_amount"] > 0 else 0.0,
        axis=1,
    )
    budget_merged["breach_flag"] = budget_merged.apply(
        lambda r: "Y" if (r["budget_amount"] > 0 and r["actual_net_spend"] > r["budget_amount"]) else "N",
        axis=1,
    )

    def _status(r: pd.Series) -> str:
        if r["budget_amount"] <= 0:
            return "NO_BUDGET"
        if r["actual_net_spend"] > r["budget_amount"]:
            return "BREACH"
        if r["utilisation_pct"] >= 85.0:
            return "WARNING"
        return "WITHIN_BUDGET"

    budget_merged["status_label"] = budget_merged.apply(_status, axis=1)
    budget_merged = budget_merged.sort_values(["year_month", "category_id"]).reset_index(drop=True)

    # Monthly Reconciliation Summary
    recon_rows = []
    for ym, grp in fact_txn_df.groupby("year_month"):
        gross_exp = round(grp.loc[grp["transaction_type"] == "EXPENSE", "gross_amount"].sum(), 2)
        ref_tot = round(grp.loc[grp["transaction_type"] == "REFUND", "gross_amount"].sum(), 2)
        net_tot = round(grp["net_amount"].sum(), 2)
        recon_rows.append({
            "year_month": ym,
            "valid_txn_count": int(len(grp)),
            "expense_count": int((grp["transaction_type"] == "EXPENSE").sum()),
            "refund_count": int((grp["transaction_type"] == "REFUND").sum()),
            "uncategorised_count": int((grp["is_uncategorised"] == "Y").sum()),
            "gross_expense_total": gross_exp,
            "refund_offset_total": ref_tot,
            "net_monthly_spend": net_tot,
            "reconciled_formula_check": round(gross_exp - ref_tot, 2),
            "variance_vs_formula": round(net_tot - (gross_exp - ref_tot), 2),
        })
    recon_df = pd.DataFrame(recon_rows).sort_values("year_month").reset_index(drop=True)

    # Persist processed CSVs
    fact_txn_df.to_csv(output_dir / "fact_transactions.csv", index=False)
    dim_date_df.to_csv(output_dir / "dim_date.csv", index=False)
    dim_cat_df.to_csv(output_dir / "dim_category.csv", index=False)
    fact_budget_df.to_csv(output_dir / "fact_budget.csv", index=False)
    quarantine_df.to_csv(output_dir / "quarantined_records.csv", index=False)
    budget_merged.to_csv(output_dir / "budget_breach_summary.csv", index=False)
    recon_df.to_csv(output_dir / "reconciliation_summary.csv", index=False)

    # Generate Oracle load script only when writing to canonical processed dir
    if output_dir.resolve() == PROCESSED_DIR.resolve():
        write_oracle_load_script(dim_date_df, dim_cat_df, fact_budget_df, fact_txn_df)

    return {
        "raw": raw_df,
        "fact_transactions": fact_txn_df,
        "dim_date": dim_date_df,
        "dim_category": dim_cat_df,
        "fact_budget": fact_budget_df,
        "quarantined": quarantine_df,
        "budget_breach": budget_merged,
        "reconciliation": recon_df,
    }


if __name__ == "__main__":
    results = run_pipeline()
    print(f"Raw rows loaded:       {len(results['raw'])}")
    print(f"Valid transactions:    {len(results['fact_transactions'])}")
    print(f"Quarantined rows:      {len(results['quarantined'])}")
    print(f"Uncategorised kept:    {(results['fact_transactions']['is_uncategorised'] == 'Y').sum()}")
    print(f"Refunds retained:      {(results['fact_transactions']['transaction_type'] == 'REFUND').sum()}")
    print(f"Budget breaches found: {(results['budget_breach']['breach_flag'] == 'Y').sum()}")
