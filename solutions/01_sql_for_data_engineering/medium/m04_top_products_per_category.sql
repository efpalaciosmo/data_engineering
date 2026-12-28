-- m04_top_products_per_category (medium) · lesson 5
-- Data: data/retail.sql (same tables as the lessons)
-- Task: The top 2 products by revenue in each category, keeping ties (use rank()). rnk is the rank.
-- Revenue rounded to 2 decimals. Products never sold are not included. revenue = quantity * unit_price * (1 - discount) from order_items, completed orders only.
-- Output columns: category, name, revenue, rnk
-- ORDER BY: category, rnk, name
WITH pr AS (
  SELECT p.category, p.name, sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM order_items i
  JOIN orders o   ON o.order_id = i.order_id AND o.status = 'completed'
  JOIN products p ON p.product_id = i.product_id
  GROUP BY p.category, p.name
), ranked AS (
  SELECT *, rank() OVER (PARTITION BY category ORDER BY revenue DESC) AS rnk FROM pr
)
SELECT category, name, round(revenue, 2) AS revenue, rnk
FROM ranked
WHERE rnk <= 2
ORDER BY category, rnk, name;
