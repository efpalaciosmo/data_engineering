-- m02_cancellation_rate (medium) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Per day, the share of trips that were cancelled (by anyone), counting only trips where BOTH the
-- client and the driver are not banned. Round to 2 decimals.
-- Output columns: request_date, cancellation_rate
-- ORDER BY: request_date
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k m02
SELECT t.request_date, round(avg(CASE WHEN t.status LIKE 'cancelled%' THEN 1.0 ELSE 0 END), 2) AS cancellation_rate
FROM trips t
JOIN users c ON c.user_id = t.client_id AND NOT c.banned
JOIN users d ON d.user_id = t.driver_id AND NOT d.banned
GROUP BY t.request_date
ORDER BY t.request_date;
