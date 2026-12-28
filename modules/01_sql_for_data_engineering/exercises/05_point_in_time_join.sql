-- Exercise 5: point-in-time (as-of) join against an SCD Type 2 dimension
-- Tables:
--   dim_customer_scd2(customer_id INT, city TEXT, valid_from TIMESTAMP, valid_to TIMESTAMP)
--     valid_to IS NULL means 'current'. Intervals are half-open: [valid_from, valid_to)
--   orders(order_id INT, customer_id INT, order_ts TIMESTAMP)
-- Return the city the customer lived in AT THE TIME of each order. Keep orders whose customer is
-- unknown (city NULL).
-- Output columns: order_id, customer_id, city   ORDER BY order_id
-- Your answer below. Replace the placeholder query.
SELECT NULL AS todo WHERE FALSE;
