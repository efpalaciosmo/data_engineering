-- m02_star_query (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Net revenue and number of distinct orders per month and store, completed orders only.
-- month is the first day of the month as a DATE.
-- Output columns: month, store_name, orders, revenue
-- ORDER BY: month, store_name
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m02
SELECT CAST(date_trunc('month', o.order_ts) AS DATE) AS month, s.name AS store_name,
       count(DISTINCT o.order_id) AS orders,
       sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
FROM orders o
JOIN order_items i USING (order_id)
JOIN stores s USING (store_id)
WHERE o.status = 'completed'
GROUP BY ALL
ORDER BY month, store_name;
