-- m05_month_over_month (medium) · lesson 6
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Monthly revenue, the previous month's revenue, and growth in percent rounded to 1 decimal
-- (NULL for the first month). month is a DATE (first day of the month). Revenue values rounded to 2
-- decimals. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: month, revenue, prev_revenue, growth_pct
-- ORDER BY: month
WITH monthly AS (
  SELECT date_trunc('month', o.order_ts)::DATE AS month,
         sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM orders o JOIN order_items i ON i.order_id = o.order_id
  WHERE o.status = 'completed'
  GROUP BY 1
)
SELECT month, round(revenue, 2) AS revenue,
       round(lag(revenue) OVER (ORDER BY month), 2) AS prev_revenue,
       round(100 * (revenue - lag(revenue) OVER (ORDER BY month))
             / lag(revenue) OVER (ORDER BY month), 1) AS growth_pct
FROM monthly
ORDER BY month;
