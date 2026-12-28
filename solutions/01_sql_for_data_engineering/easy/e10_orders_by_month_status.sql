-- e10_orders_by_month_status (easy) · lesson 2
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Number of orders per calendar month and status (all statuses). month is the first day of the
-- month as a DATE.
-- Output columns: month, status, orders
-- ORDER BY: month, status
SELECT date_trunc('month', order_ts)::DATE AS month, status, count(*) AS orders
FROM orders
GROUP BY 1, 2
ORDER BY month, status;
