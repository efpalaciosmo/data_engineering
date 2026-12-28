-- e04_duplicate_transactions (easy) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Transaction ids that appear more than once, with the number of copies.
-- Output columns: txn_id, copies
-- ORDER BY: txn_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k e04
SELECT txn_id, count(*) AS copies FROM transactions GROUP BY txn_id HAVING count(*) > 1 ORDER BY txn_id;
