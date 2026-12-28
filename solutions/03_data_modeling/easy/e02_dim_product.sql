-- e02_dim_product (easy) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Build a product dimension. product_key = 1, 2, 3... in product_id order. status is
-- 'active' or 'discontinued' (from is_active). Add the unknown member
-- (-1, NULL, 'Unknown', 'Unknown', 'unknown').
-- Output columns: product_key, product_id, name, category, status
-- ORDER BY: product_key
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k e02
SELECT row_number() OVER (ORDER BY product_id) AS product_key, product_id, name, category,
       CASE WHEN is_active THEN 'active' ELSE 'discontinued' END AS status
FROM products
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', 'unknown'
ORDER BY product_key;
