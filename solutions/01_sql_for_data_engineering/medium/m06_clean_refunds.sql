-- m06_clean_refunds (medium) · lesson 7
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Clean raw_refunds. amount: amount_text trimmed, thousands commas removed, as DECIMAL(10,2)
-- (NULL if it can't be parsed). refund_date: refunded_on as DATE (NULL if it can't be parsed).
-- status: 'bad amount' if amount is NULL, else 'bad date' if refund_date is NULL, else
-- 'unknown order' if order_id is not in orders, else 'ok'.
-- Output columns: refund_id, order_id, amount, refund_date, status
-- ORDER BY: refund_id
WITH parsed AS (
  SELECT refund_id, order_id,
         try_cast(replace(trim(amount_text), ',', '') AS DECIMAL(10,2)) AS amount,
         try_cast(refunded_on AS DATE) AS refund_date
  FROM raw_refunds
)
SELECT p.refund_id, p.order_id, p.amount, p.refund_date,
       CASE WHEN p.amount IS NULL THEN 'bad amount'
            WHEN p.refund_date IS NULL THEN 'bad date'
            WHEN NOT EXISTS (SELECT 1 FROM orders o WHERE o.order_id = p.order_id) THEN 'unknown order'
            ELSE 'ok' END AS status
FROM parsed p
ORDER BY p.refund_id;
