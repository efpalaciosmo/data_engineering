-- m04_monthly_active_users (medium) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Monthly active users (distinct) and the change from the previous month (NULL for the first).
-- month is the first day of the month.
-- Output columns: month, active_users, change
-- ORDER BY: month
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k m04
WITH m AS (
  SELECT CAST(date_trunc('month', login_date) AS DATE) AS month, count(DISTINCT user_id) AS active_users
  FROM logins GROUP BY 1
)
SELECT month, active_users, active_users - lag(active_users) OVER (ORDER BY month) AS change
FROM m ORDER BY month;
