-- h04_sessions (hard) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Group each account's movements (without the duplicate) into sessions: a new session starts when
-- more than 30 minutes passed since the previous movement. Sessions are numbered 1, 2, 3...
-- Output columns: account_id, session, movements, net_amount
-- ORDER BY: account_id, session
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k h04
WITH one AS (SELECT DISTINCT * FROM transactions),
flagged AS (
  SELECT account_id, txn_ts, amount,
         CASE WHEN txn_ts - lag(txn_ts) OVER (PARTITION BY account_id ORDER BY txn_ts) <= INTERVAL 30 MINUTE
              THEN 0 ELSE 1 END AS is_new
  FROM one
),
numbered AS (
  SELECT *, sum(is_new) OVER (PARTITION BY account_id ORDER BY txn_ts) AS session FROM flagged
)
SELECT account_id, session, count(*) AS movements, sum(amount) AS net_amount
FROM numbered
GROUP BY account_id, session
ORDER BY account_id, session;
