-- m03_category_share (medium) · lesson 4
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Revenue per category and its share of total revenue in percent, rounded to 1 decimal.
-- Revenue rounded to 2 decimals. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: category, revenue, pct_of_total
-- ORDER BY: revenue DESC
WITH cat AS (
  SELECT p.category, sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM order_items i
  JOIN orders o   ON o.order_id = i.order_id AND o.status = 'completed'
  JOIN products p ON p.product_id = i.product_id
  GROUP BY p.category
)
SELECT category, round(revenue, 2) AS revenue,
       round(100 * revenue / sum(revenue) OVER (), 1) AS pct_of_total
FROM cat
ORDER BY revenue DESC;
