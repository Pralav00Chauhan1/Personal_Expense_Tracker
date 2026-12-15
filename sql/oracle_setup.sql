-- Adaptation for Oracle
CREATE TABLE expense_transactions (
    transaction_date DATE,
    month_key VARCHAR2(7),
    description VARCHAR2(200),
    category VARCHAR2(30),
    amount NUMBER(12,2),
    transaction_type VARCHAR2(10),
    CONSTRAINT expense_type_ck CHECK (transaction_type IN ('Expense', 'Refund'))
);

CREATE TABLE category_budgets (
    category VARCHAR2(30) PRIMARY KEY,
    budget_amount NUMBER(12,2)
);

CREATE OR REPLACE PROCEDURE check_category_budget (
    p_category IN VARCHAR2,
    p_budget IN NUMBER
) AS
    v_net_spend NUMBER;
BEGIN
    SELECT SUM(CASE WHEN transaction_type = 'Expense'
                    THEN amount ELSE -amount END)
    INTO v_net_spend
    FROM expense_transactions
    WHERE category = p_category;

    IF NVL(v_net_spend, 0) > p_budget THEN
        DBMS_OUTPUT.PUT_LINE(p_category || ' budget breached. Over by Rs ' ||
            (v_net_spend - p_budget));
    ELSE
        DBMS_OUTPUT.PUT_LINE(p_category || ' budget is within limit.');
    END IF;
END;
/
