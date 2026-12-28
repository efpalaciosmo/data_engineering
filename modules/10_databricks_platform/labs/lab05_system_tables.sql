-- Lab 05 · System tables (availability varies; Free Edition exposes a subset).
-- Run each block in the SQL editor. TODO items are at the end.

-- Who ran what job, how long, with what result (last 7 days)
SELECT job_id, run_id, result_state, period_start_time, period_end_time,
       timestampdiff(SECOND, period_start_time, period_end_time) AS seconds
FROM system.lakeflow.job_run_timeline
WHERE period_start_time >= current_date() - INTERVAL 7 DAYS
ORDER BY period_start_time DESC;

-- DBU usage by product and day
SELECT usage_date, billing_origin_product, sku_name, sum(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY usage_date DESC, dbus DESC;

-- Table lineage: what reads from silver.orders_silver?
SELECT DISTINCT source_table_full_name, target_table_full_name, entity_type
FROM system.access.table_lineage
WHERE source_table_full_name LIKE '%orders_silver%';

-- TODO 1: estimate the cost of each job in the last 30 days by joining system.billing.usage
--         (usage_metadata.job_id) with system.billing.list_prices (price at usage time).
-- TODO 2: list the 10 slowest queries on your SQL warehouse from system.query.history.
-- TODO 3: from system.access.audit, who changed grants on schema gold?
