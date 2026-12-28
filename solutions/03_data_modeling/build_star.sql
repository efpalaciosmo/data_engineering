CREATE OR REPLACE TABLE dim_customer AS
SELECT CAST(ROW_NUMBER() OVER (ORDER BY customer_id) AS INT) AS customer_key,
       customer_id, full_name, city
FROM customers
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown';

CREATE OR REPLACE TABLE dim_product AS
SELECT CAST(ROW_NUMBER() OVER (ORDER BY product_id) AS INT) AS product_key,
       product_id, sku, name, category
FROM products
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', 'Unknown';
-- Note: ROW_NUMBER keys are fine for a full rebuild. For incremental loads you need STABLE keys:
-- an identity column (Delta: GENERATED ALWAYS AS IDENTITY) or a hash of the business key.

CREATE OR REPLACE TABLE dim_date AS
WITH bounds AS (
  SELECT MIN(CAST(ordered_at AS DATE)) AS d0, MAX(CAST(ordered_at AS DATE)) AS d1 FROM orders
),
spine AS (
  SELECT CAST(gs AS DATE) AS date
  FROM bounds, generate_series(bounds.d0, bounds.d1, INTERVAL 1 DAY) AS t(gs)
)
SELECT CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
       date,
       CAST(year(date) AS INT)  AS year,
       CAST(month(date) AS INT) AS month,
       CAST(day(date) AS INT)   AS day,
       CAST(isodow(date) AS INT) AS day_of_week,
       isodow(date) IN (6, 7)   AS is_weekend
FROM spine;

CREATE OR REPLACE TABLE fact_order_line AS
SELECT ol.order_id,
       ol.line_no,
       CAST(strftime(CAST(o.ordered_at AS DATE), '%Y%m%d') AS INT) AS date_key,
       COALESCE(dc.customer_key, -1) AS customer_key,
       COALESCE(dp.product_key, -1)  AS product_key,
       ol.quantity,
       CAST(ol.unit_price AS DOUBLE) AS unit_price,
       CAST(ol.quantity * ol.unit_price AS DOUBLE) AS line_amount
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id AND o.status <> 'cancelled'
LEFT JOIN dim_customer dc ON dc.customer_id = o.customer_id
LEFT JOIN dim_product  dp ON dp.product_id  = ol.product_id;
