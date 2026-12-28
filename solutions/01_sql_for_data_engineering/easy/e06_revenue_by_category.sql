-- e06_revenue_by_category (easy) · lesson 2
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Revenue per product category, rounded to 2 decimals.
-- revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: category, revenue
-- ORDER BY: revenue DESC
SELECT p.category, round(sum(i.quantity * i.unit_price * (1 - i.discount)), 2) AS revenue
FROM order_items i
JOIN orders o   ON o.order_id = i.order_id
JOIN products p ON p.product_id = i.product_id
WHERE o.status = 'completed'
GROUP BY p.category
ORDER BY revenue DESC;
