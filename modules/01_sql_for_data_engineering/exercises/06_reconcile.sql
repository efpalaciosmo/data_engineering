-- Exercise 6: reconcile a source table with a target table
-- Tables: source(id INT, name TEXT, amount DOUBLE), target(id INT, name TEXT, amount DOUBLE)
-- Classify differences by id:
--   'missing_in_target'    id exists in source only
--   'unexpected_in_target' id exists in target only
--   'changed'              id in both but name or amount differ (NULL vs NULL counts as EQUAL)
-- Rows that are identical must not appear.
-- Output columns: change_type, id   ORDER BY change_type, id
-- Your answer below. Replace the placeholder query.
SELECT NULL AS todo WHERE FALSE;
