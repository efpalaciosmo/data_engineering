-- e03_dim_date (easy) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: Build a date dimension with one row per day, without gaps, from the first to the last
-- order date. date_key is yyyymmdd as an integer, quarter is 1 to 4, is_weekend is true
-- for Saturday and Sunday.
-- Output columns: date_key, date, month_name, quarter, is_weekend
-- ORDER BY: date_key
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k e03
WITH bounds AS (
  SELECT CAST(min(order_ts) AS DATE) AS d0, CAST(max(order_ts) AS DATE) AS d1 FROM orders
)
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key, CAST(d AS DATE) AS date,
       monthname(d) AS month_name, quarter(d) AS quarter, isodow(d) IN (6, 7) AS is_weekend
FROM bounds, generate_series(bounds.d0, bounds.d1, INTERVAL 1 DAY) AS t(d)
ORDER BY date_key;
