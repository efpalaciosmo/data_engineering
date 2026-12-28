-- m03_running_balance (medium) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: The balance of each account after every movement. Remove the duplicated movement first.
-- Output columns: account_id, txn_id, amount, balance
-- ORDER BY: account_id, txn_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k m03
WITH one AS (SELECT DISTINCT * FROM transactions)
SELECT account_id, txn_id, amount,
       sum(amount) OVER (PARTITION BY account_id ORDER BY txn_ts, txn_id) AS balance
FROM one
ORDER BY account_id, txn_id;
