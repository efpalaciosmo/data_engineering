-- e01_filter_sort (easy) · lesson 1
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Active products priced from 20 to 200 (both included).
-- Output columns: name, category, unit_price
-- ORDER BY: unit_price DESC, name
SELECT name, category, unit_price
FROM products
WHERE is_active AND unit_price BETWEEN 20 AND 200
ORDER BY unit_price DESC, name;
