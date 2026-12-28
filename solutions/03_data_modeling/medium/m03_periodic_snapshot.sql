-- m03_periodic_snapshot (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Monthly customer snapshot from January to May 2024: one row per customer and month,
-- starting in the customer's signup month, INCLUDING months with no orders (zeros).
-- orders and revenue are for that month, completed orders only. lifetime_revenue is the
-- running total up to and including the month.
-- Output columns: month, customer_id, orders, revenue, lifetime_revenue
-- ORDER BY: customer_id, month
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m03
WITH months AS (
  SELECT CAST(m AS DATE) AS month
  FROM generate_series(DATE '2024-01-01', DATE '2024-05-01', INTERVAL 1 MONTH) AS t(m)
),
sales AS (
  SELECT o.customer_id, CAST(date_trunc('month', o.order_ts) AS DATE) AS month,
         count(DISTINCT o.order_id) AS orders,
         sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM orders o JOIN order_items i USING (order_id)
  WHERE o.status = 'completed'
  GROUP BY ALL
)
SELECT m.month, c.customer_id, coalesce(s.orders, 0) AS orders, coalesce(s.revenue, 0) AS revenue,
       sum(coalesce(s.revenue, 0)) OVER (PARTITION BY c.customer_id ORDER BY m.month) AS lifetime_revenue
FROM customers c
JOIN months m ON m.month >= CAST(date_trunc('month', c.signup_date) AS DATE)
LEFT JOIN sales s ON s.customer_id = c.customer_id AND s.month = m.month
ORDER BY c.customer_id, m.month;
