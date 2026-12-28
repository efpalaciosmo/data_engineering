-- h07_scd2_from_snapshots (hard) · lesson 8
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Build an SCD type 2 table from the monthly customer_snapshots. A new version starts only when
-- the city changes (A -> B -> A is three versions). valid_from = first snapshot of the version,
-- valid_to = valid_from of the next version (NULL for the current one), is_current = valid_to IS NULL.
-- Output columns: customer_id, city, valid_from, valid_to, is_current
-- ORDER BY: customer_id, valid_from
WITH changes AS (
  SELECT customer_id, snapshot_date, city,
         CASE WHEN city IS DISTINCT FROM lag(city) OVER w THEN 1 ELSE 0 END AS changed
  FROM customer_snapshots
  WINDOW w AS (PARTITION BY customer_id ORDER BY snapshot_date)
), versions AS (
  SELECT *, sum(changed) OVER (PARTITION BY customer_id ORDER BY snapshot_date
                               ROWS UNBOUNDED PRECEDING) AS version
  FROM changes
), collapsed AS (
  SELECT customer_id, version, city, min(snapshot_date) AS valid_from
  FROM versions GROUP BY customer_id, version, city
)
SELECT customer_id, city, valid_from,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) AS valid_to,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) IS NULL AS is_current
FROM collapsed
ORDER BY customer_id, valid_from;
