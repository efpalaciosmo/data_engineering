-- Window + QUALIFY. The second ORDER BY key makes the choice deterministic (idempotent reruns).
SELECT customer_id, email, updated_at
FROM customers_raw
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY customer_id ORDER BY updated_at DESC, ingestion_id DESC
) = 1
ORDER BY customer_id;
-- Portable version (T-SQL): put ROW_NUMBER() in a CTE and filter WHERE rn = 1.
