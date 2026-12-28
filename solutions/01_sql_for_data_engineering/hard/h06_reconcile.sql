SELECT
  CASE
    WHEN t.id IS NULL THEN 'missing_in_target'
    WHEN s.id IS NULL THEN 'unexpected_in_target'
    ELSE 'changed'
  END AS change_type,
  COALESCE(s.id, t.id) AS id
FROM source s
FULL OUTER JOIN target t ON s.id = t.id
WHERE s.id IS NULL
   OR t.id IS NULL
   OR s.name   IS DISTINCT FROM t.name      -- null-safe: NULL vs NULL is "not distinct"
   OR s.amount IS DISTINCT FROM t.amount
ORDER BY change_type, id;
-- At scale you compare a row hash instead of every column, e.g. md5(concat_ws('|', ...)),
-- and only compare full rows for the ids whose hash differs.
