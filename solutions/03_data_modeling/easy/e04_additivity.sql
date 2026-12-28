-- e04_additivity (easy) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Per product category, over completed orders: units sold, net revenue
-- (quantity * unit_price * (1 - discount)) and the average price paid per unit
-- (revenue divided by units, NOT the average of unit_price), rounded to 2 decimals.
-- Output columns: category, units, net_revenue, avg_unit_price
-- ORDER BY: category
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k e04
SELECT p.category, sum(i.quantity) AS units,
       sum(i.quantity * i.unit_price * (1 - i.discount)) AS net_revenue,
       round(sum(i.quantity * i.unit_price * (1 - i.discount)) / sum(i.quantity), 2) AS avg_unit_price
FROM order_items i
JOIN orders o USING (order_id)
JOIN products p USING (product_id)
WHERE o.status = 'completed'
GROUP BY p.category
ORDER BY p.category;
