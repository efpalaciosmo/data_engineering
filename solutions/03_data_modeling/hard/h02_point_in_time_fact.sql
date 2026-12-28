-- h02_point_in_time_fact (hard) · lesson 3
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: For the completed orders of the customers that appear in customer_snapshots, return the
-- net amount of the order, the city the customer lived in WHEN ordering and the city they
-- live in now. A version is valid from its snapshot date up to, not including, the next one.
-- Output columns: order_id, customer_id, city_at_order, current_city, net_amount
-- ORDER BY: order_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k h02
WITH flagged AS (
  SELECT customer_id, city, snapshot_date,
         lag(city) OVER (PARTITION BY customer_id ORDER BY snapshot_date) AS before
  FROM customer_snapshots
),
versions AS (
  SELECT customer_id, city, before AS previous_city, snapshot_date AS valid_from,
         lead(snapshot_date) OVER (PARTITION BY customer_id ORDER BY snapshot_date) AS valid_to
  FROM flagged
  WHERE before IS DISTINCT FROM city
),
amounts AS (
  SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS net_amount FROM order_items GROUP BY order_id
),
latest AS (SELECT customer_id, city AS current_city FROM versions WHERE valid_to IS NULL)
SELECT o.order_id, o.customer_id, v.city AS city_at_order, l.current_city, a.net_amount
FROM orders o
JOIN amounts a USING (order_id)
JOIN versions v ON v.customer_id = o.customer_id AND o.order_ts >= v.valid_from
              AND (o.order_ts < v.valid_to OR v.valid_to IS NULL)
JOIN latest l ON l.customer_id = o.customer_id
WHERE o.status = 'completed'
ORDER BY o.order_id;
