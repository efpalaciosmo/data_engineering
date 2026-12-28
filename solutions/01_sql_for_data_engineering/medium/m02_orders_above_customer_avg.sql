-- m02_orders_above_customer_avg (medium) · lesson 4
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Completed orders whose revenue is strictly greater than that customer's average completed
-- order revenue. Revenue rounded to 2 decimals. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: customer_id, order_id, revenue
-- ORDER BY: customer_id, order_id
WITH order_revenue AS (
  SELECT o.customer_id, o.order_id, sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM orders o JOIN order_items i ON i.order_id = o.order_id
  WHERE o.status = 'completed'
  GROUP BY o.customer_id, o.order_id
), with_avg AS (
  SELECT *, avg(revenue) OVER (PARTITION BY customer_id) AS customer_avg FROM order_revenue
)
SELECT customer_id, order_id, round(revenue, 2) AS revenue
FROM with_avg
WHERE revenue > customer_avg
ORDER BY customer_id, order_id;
