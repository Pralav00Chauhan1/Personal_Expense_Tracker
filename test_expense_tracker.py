import unittest
from expense_tracker import clean_transactions, summarize


class ExpenseTrackerTests(unittest.TestCase):
    def test_refund_reduces_monthly_and_category_spend(self):
        rows = [
            {"date": "2026-01-01", "description": "Grocery shop", "category": "Groceries", "amount": "1000", "type": "Expense"},
            {"date": "2026-01-05", "description": "Grocery refund", "category": "Groceries", "amount": "200", "type": "Refund"},
        ]
        transactions, issues = clean_transactions(rows)
        monthly, category, breaches = summarize(
            transactions,
            [{"category": "Groceries", "budget": "900"}],
        )
        self.assertEqual(monthly[0]["net_spend"], 800)
        self.assertEqual(category[0]["net_spend"], 800)
        self.assertEqual(breaches, [])

    def test_uncategorised_expense_is_categorised_by_keyword(self):
        rows = [
            {"date": "2026-02-01", "description": "Uber to college", "category": "Uncategorised", "amount": "350", "type": "Expense"},
        ]
        transactions, issues = clean_transactions(rows)
        self.assertEqual(transactions[0]["category"], "Transport")

    def test_invalid_date_is_reported_and_skipped(self):
        rows = [
            {"date": "01-02-2026", "description": "Bad date", "category": "Food", "amount": "100", "type": "Expense"},
        ]
        transactions, issues = clean_transactions(rows)
        self.assertEqual(len(transactions), 0)
        self.assertEqual(issues[0][1], "Invalid date")

    def test_budget_breach_is_calculated(self):
        rows = [
            {"date": "2026-03-01", "description": "Dinner", "category": "Food", "amount": "2100", "type": "Expense"},
        ]
        transactions, _ = clean_transactions(rows)
        _, _, breaches = summarize(
            transactions,
            [{"category": "Food", "budget": "1800"}],
        )
        self.assertEqual(breaches[0]["over_by"], 300)


if __name__ == "__main__":
    unittest.main()
