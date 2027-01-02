-- e03_price_bands (easy) · lesson 1
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Label each product with a band: 'budget' below 50, 'mid' from 50 up to (not including) 300,
-- 'premium' from 300.
-- Output columns: product_id, name, band
-- ORDER BY: product_id
-- Write your query below, replacing the placeholder. Run: make test-sql


SELECT product_id,
name,
CASE
WHEN unit_price < 50 THEN 'budget'
WHEN unit_price > 50 AND unit_price<300 THEN 'mid'
WHEN unit_price >= 300 THEN 'premium'
END AS band
FROM products;

