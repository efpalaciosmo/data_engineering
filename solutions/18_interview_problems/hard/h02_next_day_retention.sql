-- h02_next_day_retention (hard) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: For each first-login date (the cohort): how many users started that day, and the share of them
-- (2 decimals) who logged in again the next day.
-- Output columns: cohort_date, users, retention
-- ORDER BY: cohort_date
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k h02
WITH firsts AS (SELECT user_id, min(login_date) AS cohort_date FROM logins GROUP BY user_id),
days AS (SELECT DISTINCT user_id, login_date FROM logins)
SELECT f.cohort_date, count(*) AS users, round(count(d.user_id) * 1.0 / count(*), 2) AS retention
FROM firsts f
LEFT JOIN days d ON d.user_id = f.user_id AND d.login_date = f.cohort_date + 1
GROUP BY f.cohort_date
ORDER BY f.cohort_date;
