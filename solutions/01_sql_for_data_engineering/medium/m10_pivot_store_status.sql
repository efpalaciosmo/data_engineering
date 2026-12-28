-- m10_pivot_store_status (medium) · lesson 2
-- Data: data/retail.sql (same tables as the lessons)
-- Task: One row per store with the number of orders in each status as columns. Stores with no orders
-- in a status show 0.
-- Output columns: store_name, completed, cancelled, returned
-- ORDER BY: store_name
SELECT s.name AS store_name,
       count(o.order_id) FILTER (WHERE o.status = 'completed') AS completed,
       count(o.order_id) FILTER (WHERE o.status = 'cancelled') AS cancelled,
       count(o.order_id) FILTER (WHERE o.status = 'returned')  AS returned
FROM stores s
LEFT JOIN orders o ON o.store_id = s.store_id
GROUP BY s.name
ORDER BY store_name;
