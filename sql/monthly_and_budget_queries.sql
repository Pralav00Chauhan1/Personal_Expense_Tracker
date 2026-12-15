-- SQLite / general SQL queries

CREATE TABLE IF NOT EXISTS transactions (
    transaction_date TEXT,
    month TEXT,
    description TEXT,
    category TEXT,
    amount REAL,
    transaction_type TEXT
);

-- Monthly totals
SELECT
    month,
    SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END) AS expenses,
    SUM(CASE WHEN transaction_type = 'Refund' THEN amount ELSE 0 END) AS refunds,
    SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE -amount END) AS net_spend
FROM transactions
GROUP BY month
ORDER BY month;

-- Category totals
SELECT
    category,
    SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END) AS expenses,
    SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE -amount END) AS net_spend
FROM transactions
GROUP BY category
ORDER BY net_spend DESC;
