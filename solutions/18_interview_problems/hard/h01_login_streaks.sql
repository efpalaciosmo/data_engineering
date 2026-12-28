-- h01_login_streaks (hard) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Users who logged in on 3 or more consecutive days: one row per streak, with its first day,
-- last day and length. A day with several logins counts once.
-- Output columns: user_id, first_day, last_day, days
-- ORDER BY: user_id, first_day
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k h01
WITH days AS (SELECT DISTINCT user_id, login_date FROM logins),
islands AS (
  SELECT user_id, login_date,
         login_date - CAST(row_number() OVER (PARTITION BY user_id ORDER BY login_date) AS INTEGER) AS island
  FROM days
)
SELECT user_id, min(login_date) AS first_day, max(login_date) AS last_day, count(*) AS days
FROM islands
GROUP BY user_id, island
HAVING count(*) >= 3
ORDER BY user_id, first_day;
