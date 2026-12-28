-- e07_customers_without_orders (easy) · lesson 3
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Customers who have never placed an order of any status.
-- Output columns: customer_id, name
-- ORDER BY: customer_id
SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)
ORDER BY c.customer_id;
