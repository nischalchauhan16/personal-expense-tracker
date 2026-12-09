"""Generate deterministic synthetic raw expense CSV and monthly budget CSV.

Includes intentional test cases required by Project No. 9 PRD:
1. Uncategorised expenses (retained and visibly tagged).
2. Refund entries (retained with mixed raw signs and casing).
3. Month-end boundary dates (Jan 31, Feb 28, Mar 31, Apr 30, May 31, Jun 30)
   with mixed date formats and late-night timestamps to verify zero date shift.
4. Data-quality edge cases (duplicates, missing/invalid amounts, invalid date).
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

CATEGORIES = [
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

# Monthly budget limits per category (in INR)
MONTHLY_BUDGETS = {
    1: 8500.00,   # Groceries
    2: 5000.00,   # Dining & Food
    3: 3500.00,   # Transport
    4: 4500.00,   # Utilities
    5: 6000.00,   # Shopping
    6: 3000.00,   # Healthcare
    7: 2500.00,   # Entertainment
    8: 1800.00,   # Subscriptions
}

MERCHANT_TEMPLATES = {
    1: [
        ("BIGBASKET GROCERY ORDER", 420, 1450),
        ("DMART SUPERMARKET", 550, 1950),
        ("BLINKIT FRESH MART", 180, 680),
        ("RELIANCE SMART BAZAAR", 390, 1600),
    ],
    2: [
        ("SWIGGY FOOD DELIVERY", 210, 780),
        ("ZOMATO DINING ORDER", 240, 890),
        ("STARBUCKS COFFEE", 280, 560),
        ("SOCIAL CAFE DINNER", 650, 1650),
    ],
    3: [
        ("UBER TRIP CITY", 140, 520),
        ("OLA CAB RIDE", 120, 480),
        ("METRO RAIL CARD RECHARGE", 300, 800),
        ("HPCL FUEL STATION", 650, 1500),
    ],
    4: [
        ("BESCOM ELECTRICITY BILL", 1100, 2400),
        ("AIRTEL FIBER BROADBAND", 799, 999),
        ("INDANE GAS REFILL", 900, 1050),
        ("JIO POSTPAID MOBILE", 499, 699),
    ],
    5: [
        ("AMAZON RETAIL PURCHASE", 450, 2400),
        ("FLIPKART ONLINE ORDER", 520, 2200),
        ("MYNTRA APPAREL", 799, 2600),
        ("DECATHLON SPORTS GEAR", 650, 1800),
    ],
    6: [
        ("APOLLO PHARMACY", 220, 950),
        ("1MG MEDICINE ORDER", 310, 1100),
        ("CLOVE HEALTH CLINIC", 500, 1400),
    ],
    7: [
        ("PVR CINEMAS TICKETS", 380, 980),
        ("BOOKMYSHOW EVENT", 450, 1200),
        ("BOWLING LOUNGE WEEKEND", 600, 1300),
    ],
    8: [
        ("NETFLIX MONTHLY PLAN", 649, 649),
        ("SPOTIFY PREMIUM", 119, 119),
        ("YOUTUBE PREMIUM", 149, 149),
        ("ICLOUD STORAGE PLAN", 219, 219),
    ],
}

UNCATEGORISED_MERCHANTS = [
    ("LOCAL BAZAAR POS 9921", 340.00),
    ("SHARMA GENERAL COUNTER", 520.00),
    ("MISC CASH VENDOR 14", 275.50),
    ("COMMUNITY KIOSK #08", 410.00),
    ("UNKNOWN MERCHANT TXN 441", 890.00),
    ("STREET MARKET STALL 22", 195.00),
    ("NEIGHBOURHOOD FAIR BOOTH", 615.00),
    ("UNMAPPED POS TERMINAL 77", 460.00),
]


def _format_date_variant(d: date, idx: int) -> str:
    """Format dates with realistic mixed CSV conventions."""
    mod = idx % 4
    if mod == 0:
        return d.strftime("%Y-%m-%d")
    if mod == 1:
        return d.strftime("%d/%m/%Y")
    if mod == 2:
        return d.strftime("%Y/%m/%d")
    return d.strftime("%d-%b-%Y")


def generate() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    rows: list[dict[str, str]] = []
    txn_counter = 1

    def next_id() -> str:
        nonlocal txn_counter
        tid = f"TXN-2026-{txn_counter:04d}"
        txn_counter += 1
        return tid

    months = [
        (2026, 1, 31),
        (2026, 2, 28),
        (2026, 3, 31),
        (2026, 4, 30),
        (2026, 5, 31),
        (2026, 6, 30),
    ]

    # Intentional monthly surge categories so PL/SQL reliably detects breaches
    surge_by_month = {
        2: {2: 3},  # Feb: extra Dining & Food
        3: {5: 3},  # Mar: extra Shopping
        4: {7: 3},  # Apr: extra Entertainment
        5: {2: 3, 5: 2},  # May: Dining & Shopping breaches
        6: {3: 3},  # Jun: Transport breach
    }

    for year, month, last_day in months:
        # 1. Fixed monthly utilities & subscriptions
        for cat_id in (4, 8):
            for desc, lo, hi in MERCHANT_TEMPLATES[cat_id]:
                day = rng.randint(2, min(25, last_day))
                d = date(year, month, day)
                amt = round(rng.uniform(lo, hi), 2) if lo != hi else float(lo)
                rows.append({
                    "transaction_id": next_id(),
                    "transaction_date": _format_date_variant(d, txn_counter),
                    "description": f"  {desc}  " if txn_counter % 3 == 0 else desc,
                    "amount": f"{amt:,.2f}" if amt >= 1000 and txn_counter % 2 == 0 else f"{amt:.2f}",
                    "transaction_type": "expense" if txn_counter % 2 == 0 else "Expense",
                    "category": "",
                })

        # 2. Variable daily expenses across Groceries, Dining, Transport, Shopping, Healthcare, Entertainment
        for cat_id, count in [(1, 6), (2, 5), (3, 4), (5, 3), (6, 2), (7, 2)]:
            extra = surge_by_month.get(month, {}).get(cat_id, 0)
            for _ in range(count + extra):
                desc, lo, hi = rng.choice(MERCHANT_TEMPLATES[cat_id])
                day = rng.randint(2, last_day - 1)
                d = date(year, month, day)
                amt = round(rng.uniform(lo, hi), 2)
                rows.append({
                    "transaction_id": next_id(),
                    "transaction_date": _format_date_variant(d, txn_counter),
                    "description": desc.lower() if txn_counter % 5 == 0 else desc,
                    "amount": f"{amt:.2f}",
                    "transaction_type": "EXPENSE" if txn_counter % 4 == 0 else "expense",
                    "category": "",
                })

        # 3. Key Test Case: Month-end boundary dates (last day + 1st day, with late-night timestamps)
        boundary_end = date(year, month, last_day)
        rows.append({
            "transaction_id": next_id(),
            "transaction_date": f"{boundary_end.strftime('%Y-%m-%d')} 23:55:00",
            "description": "SWIGGY MONTH END DINNER",
            "amount": f"{485.00 + month * 10:.2f}",
            "transaction_type": "expense",
            "category": "",
        })
        boundary_start = date(year, month, 1)
        rows.append({
            "transaction_id": next_id(),
            "transaction_date": f"{boundary_start.strftime('%Y-%m-%d')} 00:05:00",
            "description": "METRO RAIL FIRST DAY PASS",
            "amount": "250.00",
            "transaction_type": "expense",
            "category": "",
        })

        # 4. Key Test Case: Uncategorised expenses (retained and visibly tagged)
        uncat_desc, uncat_amt = UNCATEGORISED_MERCHANTS[month - 1]
        rows.append({
            "transaction_id": next_id(),
            "transaction_date": date(year, month, min(18, last_day)).strftime("%Y-%m-%d"),
            "description": uncat_desc,
            "amount": f"{uncat_amt:.2f}",
            "transaction_type": "expense",
            "category": "",
        })
        if month in (2, 5):
            extra_desc, extra_amt = UNCATEGORISED_MERCHANTS[6 if month == 2 else 7]
            rows.append({
                "transaction_id": next_id(),
                "transaction_date": date(year, month, 22).strftime("%d/%m/%Y"),
                "description": extra_desc,
                "amount": f"{extra_amt:.2f}",
                "transaction_type": "expense",
                "category": "",
            })

        # 5. Key Test Case: Refund entries (mixed negative/positive raw amounts, mixed casing)
        refund_specs = [
            (date(year, month, 14), "AMAZON RETAIL REFUND ORDER", "-420.00" if month % 2 == 1 else "420.00", " refund "),
            (date(year, month, 24), "SWIGGY ORDER CANCELLATION REFUND", "195.50", "REFUND"),
        ]
        for r_date, r_desc, r_amt, r_type in refund_specs:
            rows.append({
                "transaction_id": next_id(),
                "transaction_date": _format_date_variant(r_date, txn_counter),
                "description": r_desc,
                "amount": r_amt,
                "transaction_type": r_type,
                "category": "",
            })

    # 6. Intentional Data-Quality Defects (to be quarantined & documented, never silently lost)
    # 6a. Exact duplicate transaction_id (copies row 0 and row 10)
    rows.append(dict(rows[0]))
    rows.append(dict(rows[10]))

    # 6b. Missing / non-numeric amounts
    rows.append({
        "transaction_id": next_id(),
        "transaction_date": "2026-03-15",
        "description": "CORRUPTED POS ENTRY",
        "amount": "N/A",
        "transaction_type": "expense",
        "category": "",
    })
    rows.append({
        "transaction_id": next_id(),
        "transaction_date": "2026-04-12",
        "description": "BLANK AMOUNT ENTRY",
        "amount": "",
        "transaction_type": "expense",
        "category": "",
    })

    # 6c. Zero amount row
    rows.append({
        "transaction_id": next_id(),
        "transaction_date": "2026-05-10",
        "description": "ZERO VALUE TEST AUTH",
        "amount": "0.00",
        "transaction_type": "expense",
        "category": "",
    })

    # 6d. Invalid calendar date
    rows.append({
        "transaction_id": next_id(),
        "transaction_date": "2026-02-30",
        "description": "INVALID CALENDAR DATE RECORD",
        "amount": "350.00",
        "transaction_type": "expense",
        "category": "",
    })

    # Attach source_reference for row-level traceability
    raw_csv_path = RAW_DIR / "raw_expenses.csv"
    fieldnames = [
        "transaction_id",
        "transaction_date",
        "description",
        "amount",
        "transaction_type",
        "category",
        "source_reference",
    ]
    with raw_csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            row["source_reference"] = f"raw_expenses.csv:row_{idx:03d}"
            writer.writerow(row)

    # Write monthly budgets CSV
    budgets_path = RAW_DIR / "monthly_budgets.csv"
    budget_id = 1
    with budgets_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["budget_id", "year_month", "category_id", "category_name", "budget_amount"])
        writer.writeheader()
        cat_name_map = {cid: cname for cid, cname, _, _ in CATEGORIES}
        for year, month, _ in months:
            ym = f"{year}-{month:02d}"
            for cid, b_amt in MONTHLY_BUDGETS.items():
                writer.writerow({
                    "budget_id": budget_id,
                    "year_month": ym,
                    "category_id": cid,
                    "category_name": cat_name_map[cid],
                    "budget_amount": f"{b_amt:.2f}",
                })
                budget_id += 1

    print(f"Generated {len(rows)} raw transactions -> {raw_csv_path}")
    print(f"Generated {budget_id - 1} monthly budget rows -> {budgets_path}")


if __name__ == "__main__":
    generate()
