import csv
import html
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
DB_PATH = BASE_DIR / "expense_tracker.db"

CATEGORY_KEYWORDS = {
    "Groceries": ("grocery", "bigbasket", "supermarket"),
    "Transport": ("metro", "bus", "uber", "cab", "petrol"),
    "Food": ("pizza", "restaurant", "cafe", "swiggy", "food"),
    "Utilities": ("bill", "recharge", "internet", "electricity", "water"),
    "Shopping": ("amazon", "clothing", "shopping"),
    "Health": ("gym", "pharmacy", "medicine", "medical"),
    "Entertainment": ("movie", "concert"),
    "Education": ("book"),
}


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def clean_transactions(rows):
    cleaned = []
    data_issues = []
    for line_number, row in enumerate(rows, start=2):
        date_text = (row.get("date") or "").strip()
        description = (row.get("description") or "").strip()
        category = (row.get("category") or "").strip()
        amount_text = (row.get("amount") or "").strip()
        transaction_type = (row.get("type") or "").strip().title()

        try:
            date = datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            data_issues.append([line_number, "Invalid date", date_text])
            continue

        try:
            amount = float(amount_text)
        except ValueError:
            data_issues.append([line_number, "Invalid amount", amount_text])
            continue

        amount = abs(amount)
        if category.lower() in ("", "uncategorised", "uncategorized"):
            category = "Uncategorised"
            text = description.lower()
            for suggested_category, keywords in CATEGORY_KEYWORDS.items():
                if any(keyword in text for keyword in keywords):
                    category = suggested_category
                    break

        if amount == 0:
            data_issues.append([line_number, "Zero amount", description])
        if not transaction_type:
            transaction_type = "Expense"
        if category == "Uncategorised":
            data_issues.append([line_number, "Uncategorised expense", description])

        cleaned.append({
            "date": date.strftime("%Y-%m-%d"),
            "month": date.strftime("%Y-%m"),
            "description": description,
            "category": category,
            "amount": amount,
            "type": "Refund" if transaction_type == "Refund" else "Expense",
        })
    return cleaned, data_issues


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def summarize(transactions, budgets):
    monthly = {}
    category = {}
    monthly_category = {}
    for transaction in transactions:
        month = transaction["month"]
        category_name = transaction["category"]
        signed_amount = transaction["amount"]
        if transaction["type"] == "Refund":
            signed_amount = -signed_amount

        monthly.setdefault(month, {"month": month, "expenses": 0.0, "refunds": 0.0, "net_spend": 0.0})
        category.setdefault(category_name, {"category": category_name, "expenses": 0.0, "refunds": 0.0, "net_spend": 0.0})
        monthly_category_key = (month, category_name)
        monthly_category.setdefault(monthly_category_key, {
            "month": month,
            "category": category_name,
            "net_spend": 0.0,
        })

        if transaction["type"] == "Refund":
            monthly[month]["refunds"] += transaction["amount"]
            category[category_name]["refunds"] += transaction["amount"]
        else:
            monthly[month]["expenses"] += transaction["amount"]
            category[category_name]["expenses"] += transaction["amount"]
        monthly[month]["net_spend"] += signed_amount
        category[category_name]["net_spend"] += signed_amount
        monthly_category[monthly_category_key]["net_spend"] += signed_amount

    monthly_rows = sorted(monthly.values(), key=lambda row: row["month"])
    category_rows = sorted(category.values(), key=lambda row: row["category"])

    category_budgets = {row["category"]: float(row["budget"]) for row in budgets}
    breaches = []
    for row in sorted(monthly_category.values(), key=lambda item: (item["month"], item["category"])):
        budget = category_budgets.get(row["category"])
        if budget is not None:
            net_spend = row["net_spend"]
            if net_spend > budget:
                breaches.append({
                    "month": row["month"],
                    "category": row["category"],
                    "budget": budget,
                    "net_spend": net_spend,
                    "over_by": net_spend - budget,
                })
    return monthly_rows, category_rows, breaches


def create_database(transactions, monthly_rows, category_rows, breaches):
    if DB_PATH.exists():
        DB_PATH.unlink()
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.executescript("""
        CREATE TABLE transactions (
            transaction_date TEXT,
            month TEXT,
            description TEXT,
            category TEXT,
            amount REAL,
            transaction_type TEXT
        );
        CREATE TABLE monthly_summary (
            month TEXT PRIMARY KEY,
            expenses REAL,
            refunds REAL,
            net_spend REAL
        );
        CREATE TABLE category_summary (
            category TEXT PRIMARY KEY,
            expenses REAL,
            refunds REAL,
            net_spend REAL
        );
        CREATE TABLE budget_breaches (
            month TEXT,
            category TEXT,
            budget REAL,
            net_spend REAL,
            over_by REAL
        );
    """)
    cursor.executemany(
        "INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?)",
        [(t["date"], t["month"], t["description"], t["category"], t["amount"], t["type"]) for t in transactions],
    )
    cursor.executemany(
        "INSERT INTO monthly_summary VALUES (?, ?, ?, ?)",
        [(r["month"], r["expenses"], r["refunds"], r["net_spend"]) for r in monthly_rows],
    )
    cursor.executemany(
        "INSERT INTO category_summary VALUES (?, ?, ?, ?)",
        [(r["category"], r["expenses"], r["refunds"], r["net_spend"]) for r in category_rows],
    )
    cursor.executemany(
        "INSERT INTO budget_breaches VALUES (?, ?, ?, ?, ?)",
        [(r["month"], r["category"], r["budget"], r["net_spend"], r["over_by"]) for r in breaches],
    )
    connection.commit()
    connection.close()


def make_bar_chart(category_rows):
    width = 760
    height = 320
    left = 150
    top = 20
    chart_width = 580
    chart_height = 250
    max_value = max((row["net_spend"] for row in category_rows), default=1)
    if max_value <= 0:
        max_value = 1

    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Net spending by category">'
             '<rect width="760" height="320" fill="#ffffff"/>']
    for index, row in enumerate(category_rows):
        y = top + index * 30
        bar_width = chart_width * row["net_spend"] / max_value
        label = html.escape(row["category"])
        parts.append(f'<text x="0" y="{y + 17}" font-size="13" fill="#334155">{label}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_width:.1f}" height="20" rx="4" fill="#2563eb"/>')
        parts.append(f'<text x="{left + bar_width + 8:.1f}" y="{y + 16}" font-size="12" fill="#334155">Rs {row["net_spend"]:,.0f}</text>')
    parts.append("</svg>")
    return "".join(parts)


def make_dashboard(monthly_rows, category_rows, breaches, data_issues):
    total = sum(row["net_spend"] for row in monthly_rows)
    refund_total = sum(row["refunds"] for row in monthly_rows)
    monthly_table = "".join(
        f"<tr><td>{html.escape(row['month'])}</td><td>Rs {row['expenses']:,.0f}</td>"
        f"<td>Rs {row['refunds']:,.0f}</td><td><strong>Rs {row['net_spend']:,.0f}</strong></td></tr>"
        for row in monthly_rows
    )
    breach_table = "".join(
        f"<tr><td>{html.escape(row['month'])}</td><td>{html.escape(row['category'])}</td><td>Rs {row['budget']:,.0f}</td>"
        f"<td>Rs {row['net_spend']:,.0f}</td><td>Rs {row['over_by']:,.0f}</td></tr>"
        for row in breaches
    ) or '<tr><td colspan="5">No budget breaches found.</td></tr>'
    issue_table = "".join(
        f"<tr><td>{html.escape(str(row[0]))}</td><td>{html.escape(row[1])}</td><td>{html.escape(str(row[2]))}</td></tr>"
        for row in data_issues
    ) or '<tr><td colspan="3">No data issues found.</td></tr>'

    dashboard = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Personal Expense Dashboard</title><style>
body{{font-family:Arial,sans-serif;margin:0;background:#f1f5f9;color:#0f172a}}
.wrap{{max-width:1100px;margin:auto;padding:24px}}h1{{margin-bottom:4px}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:20px 0}}
.card{{background:white;padding:18px;border-radius:10px;box-shadow:0 2px 8px #0001}}.card strong{{display:block;font-size:24px;margin-top:8px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.panel{{background:white;padding:16px;border-radius:10px;box-shadow:0 2px 8px #0001}}
table{{width:100%;border-collapse:collapse}}th,td{{padding:8px;border-bottom:1px solid #e2e8f0;text-align:left}}
@media(max-width:760px){{.cards,.grid{{grid-template-columns:1fr}}}}
</style></head><body><div class="wrap">
<h1>Personal Expense Tracker</h1><p>January-March 2026 | Source: sample expense CSV</p>
<div class="cards"><div class="card">Net spending<strong>Rs {total:,.0f}</strong></div><div class="card">Refunds<strong>Rs {refund_total:,.0f}</strong></div><div class="card">Budget breaches<strong>{len(breaches)}</strong></div></div>
<div class="grid"><div class="panel"><h2>Monthly summary</h2><table><thead><tr><th>Month</th><th>Expenses</th><th>Refunds</th><th>Net</th></tr></thead><tbody>{monthly_table}</tbody></table></div>
<div class="panel"><h2>Net spend by category</h2>{make_bar_chart(category_rows)}</div></div>
<div class="grid" style="margin-top:16px"><div class="panel"><h2>Budget breaches</h2><table><thead><tr><th>Month</th><th>Category</th><th>Budget</th><th>Net spend</th><th>Over by</th></tr></thead><tbody>{breach_table}</tbody></table></div>
<div class="panel"><h2>Data-quality report</h2><table><thead><tr><th>Row</th><th>Issue</th><th>Value</th></tr></thead><tbody>{issue_table}</tbody></table></div></div>
</div></body></html>"""
    (REPORT_DIR / "dashboard.html").write_text(dashboard, encoding="utf-8")


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    transactions, data_issues = clean_transactions(read_csv(DATA_DIR / "expenses.csv"))
    budgets = read_csv(DATA_DIR / "budgets.csv")
    monthly_rows, category_rows, breaches = summarize(transactions, budgets)

    write_csv(REPORT_DIR / "monthly_summary.csv", ["month", "expenses", "refunds", "net_spend"], monthly_rows)
    write_csv(REPORT_DIR / "category_summary.csv", ["category", "expenses", "refunds", "net_spend"], category_rows)
    write_csv(REPORT_DIR / "budget_breaches.csv", ["month", "category", "budget", "net_spend", "over_by"], breaches)
    write_csv(REPORT_DIR / "data_quality_report.csv", ["row", "issue", "value"], [
        {"row": issue[0], "issue": issue[1], "value": issue[2]} for issue in data_issues
    ])
    create_database(transactions, monthly_rows, category_rows, breaches)
    make_dashboard(monthly_rows, category_rows, breaches, data_issues)

    print(f"Processed {len(transactions)} transactions")
    print(f"Monthly totals: {len(monthly_rows)}")
    print(f"Budget breaches: {len(breaches)}")
    print(f"Dashboard: {REPORT_DIR / 'dashboard.html'}")


if __name__ == "__main__":
    main()
