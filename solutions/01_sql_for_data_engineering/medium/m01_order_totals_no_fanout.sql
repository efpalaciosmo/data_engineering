-- m01_order_totals_no_fanout (medium) · lesson 3
-- Data: data/retail.sql (same tables as the lessons)
-- Task: For each completed order: its revenue and the total paid (0 if there are no payments),
-- both rounded to 2 decimals. Orders can have several items AND several payments: don't let one
-- multiply the other. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: order_id, revenue, paid
-- ORDER BY: order_id
WITH items AS (
  SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS revenue
  FROM order_items GROUP BY order_id
), pays AS (
  SELECT order_id, sum(amount) AS paid FROM payments GROUP BY order_id
)
SELECT o.order_id, round(i.revenue, 2) AS revenue, round(coalesce(p.paid, 0), 2) AS paid
FROM orders o
JOIN items i ON i.order_id = o.order_id
LEFT JOIN pays p ON p.order_id = o.order_id
WHERE o.status = 'completed'
ORDER BY o.order_id;
