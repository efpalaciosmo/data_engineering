-- h01_scd_types (hard) · lesson 3
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: From customer_snapshots build ONE dimension that serves SCD types 2, 3 and 6: a new version
-- only when the city changes. customer_sk = 1, 2, 3... by (customer_id, valid_from).
-- previous_city is the city of the version before (NULL for the first), current_city is the
-- city of the latest version, valid_to is the next version's valid_from (NULL if current).
-- Output columns: customer_sk, customer_id, city, previous_city, current_city, valid_from, valid_to, is_current
-- ORDER BY: customer_sk
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k h01
SELECT NULL AS todo WHERE FALSE;
