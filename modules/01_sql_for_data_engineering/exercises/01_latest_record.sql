-- Exercise 1: latest record per key
-- Table: customers_raw(customer_id INT, email TEXT, updated_at TIMESTAMP, ingestion_id INT)
-- The same customer arrives many times (CDC/full extracts). Keep ONE row per customer_id:
--   the one with the greatest updated_at; if two rows tie on updated_at, keep the greatest ingestion_id.
-- Output columns: customer_id, email, updated_at   ORDER BY customer_id
-- Your answer below. Replace the placeholder query.
SELECT NULL AS todo WHERE FALSE;
