-- h03_late_arriving (hard) · lesson 3
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: The customer dimension was last loaded on 2024-03-01: it only has customers with
-- signup_date before that day. List the INFERRED MEMBERS to create: each customer_id that
-- has orders but is not in the dimension, with how many orders wait for it and the date of
-- the first one.
-- Output columns: customer_id, waiting_orders, first_order_date
-- ORDER BY: customer_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k h03
WITH dim AS (SELECT customer_id FROM customers WHERE signup_date < DATE '2024-03-01')
SELECT o.customer_id, count(*) AS waiting_orders, CAST(min(o.order_ts) AS DATE) AS first_order_date
FROM orders o
ANTI JOIN dim USING (customer_id)
GROUP BY o.customer_id
ORDER BY o.customer_id;
