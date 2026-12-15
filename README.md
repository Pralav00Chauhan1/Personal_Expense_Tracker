# Personal Expense Tracker

Project 9 from the ABES 2nd Year BTech Data Analyst project list.

## Features
- Interactive web dashboard with monthly and category filters
- Upload your own expense and budget CSV files
- Cleans dates and amounts and categorises some uncategorised transactions using keywords
- Handles refunds, monthly totals, category totals, and budget-breach alerts
- Shows data-quality issues and lets you download filtered transactions
- Retains the original report/database generation script

## Run the web app locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser and uses the sample files in `data/` until you upload your own CSVs. Expense CSVs need the columns `date,description,category,amount,type`; budget CSVs need `category,budget`. Dates should use `YYYY-MM-DD`; transaction type should be `Expense` or `Refund`.

## Deploy to Streamlit Community Cloud
1. Push this project to a GitHub repository.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) and choose **Create app**.
3. Select the repository and branch, set the app file path to `app.py`, then deploy.

The root-level `requirements.txt` installs the app dependencies during deployment. Uploaded data is processed in memory for the current app session; it is not saved persistently.

## Generate static reports and database
```bash
python3 expense_tracker.py
python3 -m unittest -v
```

The script writes reports to `reports/` and recreates `expense_tracker.db`.

## Input files
- `data/expenses.csv`
- `data/budgets.csv`

The sample data uses January-March 2026. You can either replace the sample rows or upload your own CSVs in the app.

## Static report outputs
- `reports/dashboard.html`
- `reports/monthly_summary.csv`
- `reports/category_summary.csv`
- `reports/budget_breaches.csv`
- `reports/data_quality_report.csv`
- `expense_tracker.db`

## Acceptance verification
Monthly net spend is calculated as expenses minus refunds. Budget breach means net category spending is greater than the category budget. Run the unit tests and compare the CSV totals against `data/expenses.csv`.
