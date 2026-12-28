-- e01_grain_check (easy) · lesson 1
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: State the grain of three tables with numbers: for orders, order_items and payments return
-- the table name, its number of rows and its number of distinct order_id values.
-- Output columns: table_name, n_rows, n_orders
-- ORDER BY: table_name
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k e01
SELECT 'orders' AS table_name, count(*) AS n_rows, count(DISTINCT order_id) AS n_orders FROM orders
UNION ALL
SELECT 'order_items', count(*), count(DISTINCT order_id) FROM order_items
UNION ALL
SELECT 'payments', count(*), count(DISTINCT order_id) FROM payments
ORDER BY table_name;
