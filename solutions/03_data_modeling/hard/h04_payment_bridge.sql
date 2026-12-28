-- h04_payment_bridge (hard) · lesson 4
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Build a bridge between orders and payment methods: one row per order and method, with
-- weight = share of the order's paid amount made with that method (4 decimals) and
-- allocated_amount = weight * net amount of the order's lines (2 decimals). Only orders
-- that have payments.
-- Output columns: order_id, method, weight, allocated_amount
-- ORDER BY: order_id, method
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k h04
WITH by_method AS (
  SELECT order_id, method, sum(amount) AS paid FROM payments GROUP BY order_id, method
),
weights AS (
  SELECT order_id, method, paid / sum(paid) OVER (PARTITION BY order_id) AS w FROM by_method
),
lines AS (
  SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS amount FROM order_items GROUP BY order_id
)
SELECT w.order_id, w.method, round(w.w, 4) AS weight, round(w.w * l.amount, 2) AS allocated_amount
FROM weights w JOIN lines l USING (order_id)
ORDER BY w.order_id, w.method;
