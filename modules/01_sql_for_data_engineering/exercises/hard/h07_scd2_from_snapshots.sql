-- h07_scd2_from_snapshots (hard) · lesson 8
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Build an SCD type 2 table from the monthly customer_snapshots. A new version starts only when
-- the city changes (A -> B -> A is three versions). valid_from = first snapshot of the version,
-- valid_to = valid_from of the next version (NULL for the current one), is_current = valid_to IS NULL.
-- Output columns: customer_id, city, valid_from, valid_to, is_current
-- ORDER BY: customer_id, valid_from
-- Write your query below, replacing the placeholder. Run: make test-sql
SELECT NULL AS todo WHERE FALSE;
