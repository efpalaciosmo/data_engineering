-- h10_median_order_value (hard) · lesson 9
-- Data: data/retail.sql (same tables as the lessons)
-- Task: The median completed-order revenue per store WITHOUT median(), quantile or percentile functions
-- (an interview classic). With an even number of orders, average the two middle values.
-- Round to 2 decimals. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: store_id, median_revenue
-- ORDER BY: store_id
WITH r AS (
  SELECT o.store_id, o.order_id, sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM orders o JOIN order_items i ON i.order_id = o.order_id
  WHERE o.status = 'completed'
  GROUP BY o.store_id, o.order_id
), ranked AS (
  SELECT store_id, revenue,
         row_number() OVER (PARTITION BY store_id ORDER BY revenue, order_id) AS rn,
         count(*)     OVER (PARTITION BY store_id) AS n
  FROM r
)
SELECT store_id, round(avg(revenue), 2) AS median_revenue
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)     -- integer division: one middle row if n is odd, two if even
GROUP BY store_id
ORDER BY store_id;
