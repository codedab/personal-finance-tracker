"""
Personal Finance Tracker
Milestone I - Python Project
Reads a CSV of bank transactions, categorises spending,
and prints a monthly summary with totals per category.
"""

import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path


# ─── Category Rules ────────────────────────────────────────────────────────────
# Keywords mapped to categories. Order matters — first match wins.
CATEGORY_RULES = {
    "Food & Dining": [
        "restaurant", "cafe", "coffee", "pizza", "burger", "kfc", "dominos",
        "domino's", "sushi", "grill", "eatery", "diner", "food", "kitchen",
        "bakery", "snack", "lunch", "dinner", "breakfast", "eat",
    ],
    "Groceries": [
        "supermarket", "shoprite", "spar", "market", "grocery", "vegetable",
        "fruit", "store", "provision", "wholesale",
    ],
    "Transport": [
        "uber", "bolt", "taxi", "fuel", "petrol", "diesel", "bus", "fare",
        "transport", "ride", "motor", "park", "parking", "toll",
    ],
    "Utilities": [
        "electricity", "water", "gas", "nepa", "ekedc", "ikedc", "dstv",
        "gotv", "showmax", "internet", "wifi", "airtime", "data", "mtn",
        "airtel", "glo", "9mobile",
    ],
    "Health": [
        "pharmacy", "hospital", "clinic", "doctor", "medical", "drug",
        "health", "lab", "test", "chemist",
    ],
    "Education": [
        "school", "tuition", "course", "training", "book", "library",
        "education", "lesson", "academy", "study",
    ],
    "Entertainment": [
        "cinema", "netflix", "spotify", "game", "event", "ticket",
        "entertainment", "streaming", "show", "concert",
    ],
    "Shopping": [
        "jumia", "konga", "amazon", "shopping", "clothes", "fashion",
        "shoe", "bag", "mall", "boutique",
    ],
    "Savings & Transfers": [
        "transfer", "savings", "investment", "piggybank", "cowrywise",
        "send", "receive",
    ],
    "Income": [
        "salary", "wage", "payment", "credit", "freelance", "income",
        "deposit", "stipend",
    ],
}

UNCATEGORIZED = "Uncategorized"


def categorize(description: str) -> str:
    """Match a transaction description to a category."""
    desc_lower = description.lower()
    for category, keywords in CATEGORY_RULES.items():
        for kw in keywords:
            if kw in desc_lower:
                return category
    return UNCATEGORIZED


def parse_amount(raw: str) -> float:
    """Parse amount string — handles commas and currency symbols."""
    cleaned = raw.strip().replace(",", "").replace("₦", "").replace("$", "").replace("N", "")
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"Cannot parse amount: '{raw}'")


def load_transactions(filepath: str) -> list[dict]:
    """Load and validate CSV transactions."""
    path = Path(filepath)
    if not path.exists():
        print(f"  ✗ File not found: {filepath}")
        sys.exit(1)
    if path.suffix.lower() != ".csv":
        print(f"  ✗ Expected a .csv file, got: {path.suffix}")
        sys.exit(1)

    transactions = []
    required_cols = {"date", "description", "amount", "type"}

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Normalise headers (strip spaces, lowercase)
        if reader.fieldnames is None:
            print("  ✗ CSV file is empty or has no headers.")
            sys.exit(1)

        reader.fieldnames = [h.strip().lower() for h in reader.fieldnames]
        missing = required_cols - set(reader.fieldnames)
        if missing:
            print(f"  ✗ CSV is missing required columns: {', '.join(missing)}")
            print(f"     Found columns: {', '.join(reader.fieldnames)}")
            sys.exit(1)

        for i, row in enumerate(reader, start=2):  # start=2 because row 1 is header
            try:
                date_str = row["date"].strip()
                # Try multiple date formats
                date = None
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
                    try:
                        date = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue
                if date is None:
                    print(f"  ✗ Row {i}: Unrecognised date format '{date_str}'. Use YYYY-MM-DD.")
                    continue

                amount = parse_amount(row["amount"])
                tx_type = row["type"].strip().lower()  # "debit" or "credit"
                description = row["description"].strip()
                category = categorize(description)

                transactions.append({
                    "date": date,
                    "month": date.strftime("%B %Y"),
                    "description": description,
                    "amount": amount,
                    "type": tx_type,
                    "category": category,
                })

            except (ValueError, KeyError) as e:
                print(f"  ⚠ Row {i} skipped: {e}")

    return transactions


def summarise(transactions: list[dict]) -> dict:
    """Group transactions by month → category → totals."""
    summary = defaultdict(lambda: defaultdict(lambda: {"debit": 0.0, "credit": 0.0, "count": 0}))

    for tx in transactions:
        month = tx["month"]
        cat = tx["category"]
        summary[month][cat][tx["type"]] += tx["amount"]
        summary[month][cat]["count"] += 1

    return summary


def print_separator(char="─", width=60):
    print(char * width)


def print_summary(summary: dict, transactions: list[dict]):
    """Render a clean, readable monthly summary to stdout."""
    WIDTH = 62

    print()
    print("┌" + "─" * WIDTH + "┐")
    print("│" + " PERSONAL FINANCE TRACKER — MONTHLY SUMMARY ".center(WIDTH) + "│")
    print("└" + "─" * WIDTH + "┘")

    # Sort months chronologically
    months_sorted = sorted(
        summary.keys(),
        key=lambda m: datetime.strptime(m, "%B %Y")
    )

    for month in months_sorted:
        cats = summary[month]

        # Month totals
        total_debit = sum(v["debit"] for v in cats.values())
        total_credit = sum(v["credit"] for v in cats.values())
        net = total_credit - total_debit

        print()
        print(f"  ▸ {month.upper()}")
        print("  " + "─" * (WIDTH - 2))
        print(f"  {'CATEGORY':<28} {'SPENT':>10}  {'INCOME':>10}  {'TXN':>4}")
        print("  " + "─" * (WIDTH - 2))

        for cat in sorted(cats.keys()):
            d = cats[cat]["debit"]
            c = cats[cat]["credit"]
            n = cats[cat]["count"]
            d_str = f"₦{d:,.2f}" if d else "—"
            c_str = f"₦{c:,.2f}" if c else "—"
            print(f"  {cat:<28} {d_str:>10}  {c_str:>10}  {n:>4}")

        print("  " + "═" * (WIDTH - 2))
        net_label = f"{'NET':>28}"
        net_display = f"{'₦'+f'{abs(net):,.2f}':>10}"
        net_sign = "▲ surplus" if net >= 0 else "▼ deficit"
        print(f"  {net_label} {'':>10}  {'':>10}")
        print(f"  {'Total Spent':<28} {'₦'+f'{total_debit:,.2f}':>10}")
        print(f"  {'Total Income':<28} {'':>10}  {'₦'+f'{total_credit:,.2f}':>10}")
        print(f"  {'Net':<28} {net_display:>10}  {net_sign}")

    # Overall summary across all months
    print()
    print("┌" + "─" * WIDTH + "┐")
    print("│" + " ALL-TIME SUMMARY ".center(WIDTH) + "│")
    print("└" + "─" * WIDTH + "┘")

    grand_debit = sum(tx["amount"] for tx in transactions if tx["type"] == "debit")
    grand_credit = sum(tx["amount"] for tx in transactions if tx["type"] == "credit")
    grand_net = grand_credit - grand_debit

    cat_totals = defaultdict(float)
    for tx in transactions:
        if tx["type"] == "debit":
            cat_totals[tx["category"]] += tx["amount"]

    print()
    print("  Top spending categories (all time):")
    for cat, total in sorted(cat_totals.items(), key=lambda x: -x[1])[:5]:
        bar_len = int((total / grand_debit) * 30) if grand_debit else 0
        bar = "█" * bar_len
        print(f"  {cat:<28} {bar:<30} ₦{total:,.2f}")

    print()
    print(f"  Total transactions : {len(transactions)}")
    print(f"  Total spent        : ₦{grand_debit:,.2f}")
    print(f"  Total income       : ₦{grand_credit:,.2f}")
    net_sign = "surplus ▲" if grand_net >= 0 else "deficit ▼"
    print(f"  Net balance        : ₦{abs(grand_net):,.2f} {net_sign}")
    print()


def main():
    print()
    print("  Personal Finance Tracker")
    print("  ─────────────────────────────────────")

    # Determine CSV path from argument or default
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    else:
        csv_path = "data/transactions.csv"
        print(f"  No file argument given. Using default: {csv_path}")

    print(f"  Loading: {csv_path}")
    transactions = load_transactions(csv_path)

    if not transactions:
        print("  No valid transactions found. Exiting.")
        sys.exit(0)

    print(f"  Loaded {len(transactions)} transaction(s).\n")
    summary = summarise(transactions)
    print_summary(summary, transactions)


if __name__ == "__main__":
    main()