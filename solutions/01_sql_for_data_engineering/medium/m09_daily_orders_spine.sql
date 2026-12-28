-- m09_daily_orders_spine (medium) · lesson 7
-- Data: data/retail.sql (same tables as the lessons)
-- Task: One row for EVERY day from 2024-03-01 to 2024-03-15 (both included): the number of orders
-- that day (any status) and the number of completed orders. Days without orders show 0.
-- Output columns: day, orders, completed_orders
-- ORDER BY: day
WITH spine AS (
  SELECT d::DATE AS day
  FROM generate_series(DATE '2024-03-01', DATE '2024-03-15', INTERVAL 1 DAY) AS t(d)
), daily AS (
  SELECT order_ts::DATE AS day, count(*) AS orders,
         count(*) FILTER (WHERE status = 'completed') AS completed_orders
  FROM orders GROUP BY 1
)
SELECT s.day, coalesce(d.orders, 0) AS orders, coalesce(d.completed_orders, 0) AS completed_orders
FROM spine s LEFT JOIN daily d ON d.day = s.day
ORDER BY s.day;
