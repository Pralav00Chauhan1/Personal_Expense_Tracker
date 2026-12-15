import csv
import io
from pathlib import Path

import pandas as pd
import streamlit as st

from expense_tracker import clean_transactions, summarize

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REQUIRED_EXPENSE_COLUMNS = {"date", "description", "category", "amount", "type"}
REQUIRED_BUDGET_COLUMNS = {"category", "budget"}


def read_csv_rows(upload, fallback_path, required_columns):
    content = upload.getvalue() if upload else fallback_path.read_bytes()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("CSV files must use UTF-8 encoding.") from error

    reader = csv.DictReader(io.StringIO(text))
    headers = set(reader.fieldnames or [])
    missing_columns = required_columns - headers
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing_columns))}.")
    return list(reader)


def to_csv_bytes(rows, fieldnames):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


st.set_page_config(page_title="Expense Tracker", page_icon="💸", layout="wide")
st.title("Personal Expense Tracker")
st.caption("Explore spending, refunds, and budget performance from your own CSV data.")

with st.sidebar:
    st.header("Your data")
    expense_upload = st.file_uploader("Expenses CSV", type="csv")
    budget_upload = st.file_uploader("Budgets CSV", type="csv")
    st.caption("Upload files to use your own data, or leave them empty to explore the sample.")
    st.caption("Uploads are processed for this session and are not saved to the server.")

try:
    expense_rows = read_csv_rows(
        expense_upload,
        DATA_DIR / "expenses.csv",
        REQUIRED_EXPENSE_COLUMNS,
    )
    budget_rows = read_csv_rows(
        budget_upload,
        DATA_DIR / "budgets.csv",
        REQUIRED_BUDGET_COLUMNS,
    )
    budgets = []
    for row in budget_rows:
        category = (row.get("category") or "").strip()
        try:
            budget = float(row.get("budget") or "")
        except ValueError as error:
            raise ValueError(f"Invalid budget amount for category '{category}'.") from error
        if budget < 0:
            raise ValueError(f"Budget for category '{category}' cannot be negative.")
        budgets.append({"category": category, "budget": budget})
except ValueError as error:
    st.error(str(error))
    st.stop()

transactions, data_issues = clean_transactions(expense_rows)
available_months = sorted({row["month"] for row in transactions})
available_categories = sorted({row["category"] for row in transactions})

with st.sidebar:
    selected_months = st.multiselect("Months", available_months, default=available_months)
    selected_categories = st.multiselect(
        "Categories",
        available_categories,
        default=available_categories,
    )

filtered_transactions = [
    row for row in transactions
    if row["month"] in selected_months and row["category"] in selected_categories
]
monthly_rows, category_rows, breaches = summarize(filtered_transactions, budgets)

total_expenses = sum(row["expenses"] for row in monthly_rows)
total_refunds = sum(row["refunds"] for row in monthly_rows)
net_spend = sum(row["net_spend"] for row in monthly_rows)

metric_columns = st.columns(4)
metric_columns[0].metric("Net spending", f"Rs {net_spend:,.2f}")
metric_columns[1].metric("Expenses", f"Rs {total_expenses:,.2f}")
metric_columns[2].metric("Refunds", f"Rs {total_refunds:,.2f}")
metric_columns[3].metric("Budget breaches", str(len(breaches)))

summary_column, chart_column = st.columns((1, 1))
with summary_column:
    st.subheader("Monthly summary")
    if monthly_rows:
        st.dataframe(pd.DataFrame(monthly_rows), width="stretch", hide_index=True)
    else:
        st.info("No transactions match the selected filters.")

with chart_column:
    st.subheader("Net spending by category")
    if category_rows:
        st.bar_chart(pd.DataFrame(category_rows), x="category", y="net_spend")
    else:
        st.info("No category data to chart.")

breach_column, quality_column = st.columns((1, 1))
with breach_column:
    st.subheader("Budget breaches")
    if breaches:
        st.dataframe(pd.DataFrame(breaches), width="stretch", hide_index=True)
    else:
        st.success("No budget breaches for the selected filters.")

with quality_column:
    st.subheader("Data quality")
    if data_issues:
        issue_rows = [
            {"row": issue[0], "issue": issue[1], "value": issue[2]}
            for issue in data_issues
        ]
        st.dataframe(pd.DataFrame(issue_rows), width="stretch", hide_index=True)
    else:
        st.success("No data issues found.")

st.subheader("Transactions")
if filtered_transactions:
    st.dataframe(pd.DataFrame(filtered_transactions), width="stretch", hide_index=True)
else:
    st.info("No transactions match the selected filters.")

st.download_button(
    "Download filtered transactions",
    data=to_csv_bytes(
        filtered_transactions,
        ["date", "month", "description", "category", "amount", "type"],
    ),
    file_name="filtered_transactions.csv",
    mime="text/csv",
)
