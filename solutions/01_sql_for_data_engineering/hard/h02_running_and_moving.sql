WITH daily AS (
  SELECT store_id, CAST(order_ts AS DATE) AS order_date, SUM(amount) AS revenue
  FROM orders
  GROUP BY 1, 2
)
SELECT
  store_id,
  order_date,
  revenue,
  SUM(revenue) OVER (PARTITION BY store_id ORDER BY order_date
                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue,
  -- RANGE frame = calendar window. ROWS 6 PRECEDING would be "last 7 days that had orders".
  ROUND(AVG(revenue) OVER (PARTITION BY store_id ORDER BY order_date
                           RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW), 2) AS revenue_7d_avg
FROM daily
ORDER BY store_id, order_date;
