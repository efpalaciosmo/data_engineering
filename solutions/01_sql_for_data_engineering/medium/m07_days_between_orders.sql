-- m07_days_between_orders (medium) · lesson 6
-- Data: data/retail.sql (same tables as the lessons)
-- Task: For each completed order: the order date and the number of days since the same customer's
-- previous completed order (NULL for their first one). Days are counted between dates, not times.
-- Output columns: customer_id, order_id, order_date, days_since_previous
-- ORDER BY: customer_id, order_date, order_id
SELECT customer_id, order_id, order_ts::DATE AS order_date,
       order_ts::DATE - lag(order_ts::DATE) OVER (PARTITION BY customer_id ORDER BY order_ts, order_id)
         AS days_since_previous
FROM orders
WHERE status = 'completed'
ORDER BY customer_id, order_date, order_id;
