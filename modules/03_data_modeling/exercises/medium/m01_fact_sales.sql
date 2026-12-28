-- m01_fact_sales (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Build the order line fact for every order that is not cancelled. date_key is yyyymmdd of
-- order_ts. gross_amount = quantity * unit_price, discount_amount = gross * discount,
-- net_amount = gross - discount. Round the three amounts to 2 decimals.
-- Output columns: order_id, product_id, date_key, customer_id, store_id, quantity, gross_amount, discount_amount, net_amount
-- ORDER BY: order_id, product_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m01
SELECT NULL AS todo WHERE FALSE;
