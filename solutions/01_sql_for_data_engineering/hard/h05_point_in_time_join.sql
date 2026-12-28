-- Half-open interval [valid_from, valid_to): an order exactly at a boundary matches the NEW version only.
-- The predicate lives in ON (not WHERE) so unknown customers survive the LEFT JOIN.
SELECT o.order_id, o.customer_id, d.city
FROM orders o
LEFT JOIN dim_customer_scd2 d
  ON  d.customer_id = o.customer_id
  AND o.order_ts >= d.valid_from
  AND o.order_ts <  COALESCE(d.valid_to, TIMESTAMP '9999-12-31')
ORDER BY o.order_id;
