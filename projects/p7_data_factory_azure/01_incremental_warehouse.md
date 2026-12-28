# Data Factory project 1 · Metadata driven incremental warehouse

Load six tables of a source system into a warehouse, moving only what changed, driven by a control
table. It is the pipeline design interviewers ask you to draw. Theory:
[incremental loads](../../modules/17_data_factory/lessons/03_incremental_loads.md) and
[control flow](../../modules/17_data_factory/lessons/02_expressions_and_control_flow.md).

## Acceptance criteria
- [ ] First run loads every row of `src.*` into `dw.*`, with a copy of each extract in `lake/raw/<table>/`.
- [ ] A second run with no changes reads 0 rows and writes no upsert.
- [ ] After `sql/04_simulate_changes.sql`, only the changed rows move, and `dw` matches `src`.
- [ ] Running twice never duplicates a row.
- [ ] A failing table does not stop the others, is logged, and marks the run as failed.
- [ ] Adding a seventh table needs a row in `etl.sources` and no pipeline change.

## Step 1 · The child pipeline `pl_incremental_table`
Parameters: `source_id` (int), `schema`, `table`, `key_columns`, `watermark_column`, `old_watermark`.

1. **Lookup** `NewWatermark` on dataset `ds_sql_query`, *Query*, dynamic content:
   ```text
   SELECT CONVERT(varchar(33), COALESCE(MAX([@{pipeline().parameters.watermark_column}]), '1900-01-01'), 126) AS wm
   FROM [@{pipeline().parameters.schema}].[@{pipeline().parameters.table}]
   ```
   Fixing the upper bound **before** copying means rows that change during the run go to the next one.
2. **Copy** `ToLake`: source `ds_sql_query` with the query "rows with watermark `>` old and `<=` new";
   sink `ds_lake_parquet`, folder `raw/<table>/ingest_date=<today>`, file `<run id>.parquet`.
3. **If condition** on `@greater(activity('ToLake').output.rowsCopied, 0)`. Inside, **Copy** `Upsert`:
   source the Parquet file you just wrote, sink `ds_sql_table` (schema `dw`, table from the
   parameter), *Write behavior* **Upsert**, key columns `@split(pipeline().parameters.key_columns, ',')`.
4. **Stored procedure** `etl.usp_finish_source` after it succeeds: advances the watermark and logs, in
   one transaction. Moving the watermark last is what makes a failed run safe to repeat.
5. On the **Failed** and **Skipped** outputs of the If: `etl.usp_log`, then a **Fail** activity.
   Why both? If the first copy fails, the If is skipped, not failed.

Give each Copy and Lookup a timeout of 30 minutes and 2 retries (defaults are 12 hours and none).
Test it with **Debug** and the values of one table.

## Step 2 · The parent `pl_incremental_parent`
1. **Lookup** `Sources` (turn off *First row only*): the enabled rows of `etl.sources`, with the
   watermark converted by `CONVERT(varchar(33), watermark_value, 126) AS old_watermark`.
2. **ForEach** over `@activity('Sources').output.value`, batch count 4, containing **Execute
   pipeline** (wait on completion) that passes `@item().table_name` and the rest.
3. Set the pipeline's **concurrency** to 1, so two runs never fight over the watermarks.

## Step 3 · Prove it
```sql
SELECT source, status, rows_read, logged_at FROM etl.run_log ORDER BY log_id;
SELECT table_name, watermark_value FROM etl.sources;

-- differences between source and warehouse (should return nothing)
SELECT * FROM src.customers EXCEPT SELECT * FROM dw.customers;
```
Run the parent, run it again, simulate changes, run it again. Then break one source on purpose
(`UPDATE etl.sources SET key_columns = 'nope' WHERE table_name = 'stores'`), run, read the error in
**Monitor**, fix it and **rerun from failed activity**.

## Extensions
- **Deletes:** delete a source row. It stays in `dw`: a watermark cannot see it. Add a nightly key
  comparison, or enable change tracking / CDC on the source and use it.
- **Backfill:** a pipeline that resets one table's watermark to a date and runs the child.
- **Scale:** what changes for a 500 GB table? (partitioned source reads, parallel copies, staging,
  more DIUs, and measuring before all of them).
- **Slowly changing dimension:** keep history of `customers` with a stored procedure
  ([module 03](../../modules/03_data_modeling/lessons/03_history_scd.md)).

## Interview questions this answers
Why extract to the lake first? What happens if the pipeline dies between the upsert and the
watermark update? Why `<=` a bound fixed in advance? How would you handle a source without an
update timestamp?
