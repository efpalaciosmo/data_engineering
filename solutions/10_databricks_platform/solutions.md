# Module 10 · Lab solutions

## Lab 01
```sql
GRANT USE CATALOG ON CATALOG workspace TO `analysts`;
GRANT USE SCHEMA ON SCHEMA workspace.gold TO `analysts`;
GRANT SELECT ON VIEW workspace.gold.daily_revenue TO `analysts`;
-- No grant on silver: a view lets them read the result without SELECT on the base table,
-- because the view owner's privileges are used to read silver.trips.
```
`DESCRIBE HISTORY` columns: `version`, `timestamp`, `userName`, `operation` (CREATE TABLE AS SELECT,
WRITE, MERGE, OPTIMIZE...), `operationParameters`, `operationMetrics` (rows/files written),
`readVersion`, `isolationLevel`, `isBlindAppend`.
Managed `DROP TABLE` removes metadata and (after the retention window) the data; external `DROP`
removes only metadata, files stay at the external location.

## Lab 02
2. In silver, either fix (cast, default) and keep with a flag, or route to a quarantine table with the
   raw payload so it can be replayed after the producer fixes it. Never silently drop.
3. ```sql
   CREATE TABLE IF NOT EXISTS workspace.bronze.orders_copy;
   COPY INTO workspace.bronze.orders_copy
   FROM '/Volumes/workspace/bronze/landing/orders'
   FILEFORMAT = JSON
   FORMAT_OPTIONS ('inferSchema' = 'true')
   COPY_OPTIONS ('mergeSchema' = 'true');
   ```
   COPY INTO is idempotent (skips loaded files), simple SQL, good for thousands of files and ad hoc
   loads. Auto Loader scales to millions of files, supports file notification mode, schema evolution
   with rescue, and streaming semantics.
4. Directory listing lists the path each run (simple, fine for moderate volumes; incremental listing for
   lexically ordered names). File notification mode subscribes to storage events (Event Grid + queue on
   Azure; with *managed file events* on UC external locations, Databricks sets it up for you) and scales
   to very large directories.

## Lab 03
```python
@dp.view
def customers_cdc():
    return (spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")
            .load("/Volumes/workspace/bronze/landing/customers_cdc"))

dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer",
    source="customers_cdc",
    keys=["customer_id"],
    sequence_by=F.col("seq"),
    apply_as_deletes=F.expr("op = 'D'"),
    except_column_list=["op", "seq", "_rescued_data"],
    stored_as_scd_type=2,
)
```
The target gets `__START_AT` / `__END_AT` columns; out-of-order records are handled by `sequence_by`.
Compare with your hand-written MERGE in module 05 to see what the engine does for you.

## Lab 05
```sql
-- TODO 1
SELECT u.usage_metadata.job_id AS job_id,
       round(sum(u.usage_quantity * p.pricing.effective_list.default), 2) AS est_list_cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.cloud = p.cloud
 AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_metadata.job_id IS NOT NULL AND u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY est_list_cost_usd DESC;

-- TODO 2
SELECT statement_id, executed_by, total_duration_ms, left(statement_text, 120) AS sql
FROM system.query.history
ORDER BY total_duration_ms DESC LIMIT 10;

-- TODO 3
SELECT event_time, user_identity.email, action_name, request_params
FROM system.access.audit
WHERE service_name = 'unityCatalog' AND action_name = 'updatePermissions'
  AND request_params.securable_full_name = 'workspace.gold'
ORDER BY event_time DESC;
```
List prices ignore discounts; say so when you present numbers.
