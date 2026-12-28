-- Fails the job when no orders arrived today.
SELECT IF(count(*) = 0, raise_error('no orders today'), 'ok') AS status
FROM orders_silver
WHERE created_at >= current_date();
