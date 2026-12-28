-- h09_cohort_retention (hard) · lesson 9
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Cohort retention. A customer's cohort_month is the month (DATE, first day) of their first
-- completed order. For each cohort and each month offset (0 = the cohort month, 1 = the next month...),
-- count the distinct customers of that cohort with at least one completed order in that month.
-- Only output (cohort, offset) pairs with at least one active customer.
-- Output columns: cohort_month, months_since, active_customers
-- ORDER BY: cohort_month, months_since
WITH activity AS (
  SELECT DISTINCT customer_id, date_trunc('month', order_ts)::DATE AS month
  FROM orders WHERE status = 'completed'
), cohorts AS (
  SELECT customer_id, min(month) AS cohort_month FROM activity GROUP BY customer_id
)
SELECT c.cohort_month,
       date_diff('month', c.cohort_month, a.month) AS months_since,
       count(DISTINCT a.customer_id) AS active_customers
FROM activity a JOIN cohorts c ON c.customer_id = a.customer_id
GROUP BY 1, 2
ORDER BY cohort_month, months_since;
