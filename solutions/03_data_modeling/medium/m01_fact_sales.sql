-- m01_fact_sales (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Build the order line fact for every order that is not cancelled. date_key is yyyymmdd of
-- order_ts. gross_amount = quantity * unit_price, discount_amount = gross * discount,
-- net_amount = gross - discount. Round the three amounts to 2 decimals.
-- Output columns: order_id, product_id, date_key, customer_id, store_id, quantity, gross_amount, discount_amount, net_amount
-- ORDER BY: order_id, product_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m01
SELECT i.order_id, i.product_id, CAST(strftime(o.order_ts, '%Y%m%d') AS INTEGER) AS date_key,
       o.customer_id, o.store_id, i.quantity,
       round(i.quantity * i.unit_price, 2) AS gross_amount,
       round(i.quantity * i.unit_price * i.discount, 2) AS discount_amount,
       round(i.quantity * i.unit_price * (1 - i.discount), 2) AS net_amount
FROM order_items i
JOIN orders o USING (order_id)
WHERE o.status <> 'cancelled'
ORDER BY i.order_id, i.product_id;
