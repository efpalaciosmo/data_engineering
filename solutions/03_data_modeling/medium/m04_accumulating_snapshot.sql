-- m04_accumulating_snapshot (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: One row per order that is not cancelled, with its amount (sum of its lines, net of
-- discount), its number of payments, the amount paid and payment_status:
-- 'unpaid' (nothing), 'partial', 'paid' (equal) or 'overpaid'. Do not let one child table
-- multiply the other.
-- Output columns: order_id, order_amount, n_payments, paid_amount, payment_status
-- ORDER BY: order_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m04
WITH lines AS (
  SELECT order_id, round(sum(quantity * unit_price * (1 - discount)), 2) AS order_amount
  FROM order_items GROUP BY order_id
),
pays AS (
  SELECT order_id, count(*) AS n_payments, sum(amount) AS paid_amount FROM payments GROUP BY order_id
)
SELECT o.order_id, l.order_amount, coalesce(p.n_payments, 0) AS n_payments,
       coalesce(p.paid_amount, 0) AS paid_amount,
       CASE WHEN coalesce(p.paid_amount, 0) = 0 THEN 'unpaid'
            WHEN p.paid_amount < l.order_amount THEN 'partial'
            WHEN p.paid_amount = l.order_amount THEN 'paid'
            ELSE 'overpaid' END AS payment_status
FROM orders o
JOIN lines l USING (order_id)
LEFT JOIN pays p USING (order_id)
WHERE o.status <> 'cancelled'
ORDER BY o.order_id;
