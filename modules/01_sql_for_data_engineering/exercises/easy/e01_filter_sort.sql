-- e01_filter_sort (easy) · lesson 1
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Active products priced from 20 to 200 (both included).
-- Output columns: name, category, unit_price
-- ORDER BY: unit_price DESC, name
-- Write your query below, replacing the placeholder. Run: make test-sql

SELECT
	name, category, unit_price
FROM products
WHERE unit_price BETWEEN 20 AND 200 AND is_active
ORDER BY unit_price DESC, name;

