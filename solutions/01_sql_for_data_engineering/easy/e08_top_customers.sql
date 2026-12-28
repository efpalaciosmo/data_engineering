-- e08_top_customers (easy) · lesson 3
-- Data: data/retail.sql (same tables as the lessons)
-- Task: The 3 customers with the highest revenue, rounded to 2 decimals.
-- revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: customer_id, name, revenue
-- ORDER BY: revenue DESC, customer_id  (only 3 rows)
SELECT c.customer_id, c.name,
       round(sum(i.quantity * i.unit_price * (1 - i.discount)), 2) AS revenue
FROM customers c
JOIN orders o      ON o.customer_id = c.customer_id AND o.status = 'completed'
JOIN order_items i ON i.order_id = o.order_id
GROUP BY c.customer_id, c.name
ORDER BY revenue DESC, c.customer_id
LIMIT 3;
