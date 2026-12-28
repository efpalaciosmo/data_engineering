-- m04_accumulating_snapshot (medium) · lesson 2
-- Data: the course dataset, data/retail.sql of module 01 (loaded for you by the test)
-- Task: One row per order that is not cancelled, with its amount (sum of its lines, net of
-- discount), its number of payments, the amount paid and payment_status:
-- 'unpaid' (nothing), 'partial', 'paid' (equal) or 'overpaid'. Do not let one child table
-- multiply the other.
-- Output columns: order_id, order_amount, n_payments, paid_amount, payment_status
-- ORDER BY: order_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/03_data_modeling -k m04
SELECT NULL AS todo WHERE FALSE;
