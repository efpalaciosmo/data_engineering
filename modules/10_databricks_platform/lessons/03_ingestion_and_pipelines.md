# Lesson 3 · Ingestion and declarative pipelines: Auto Loader, COPY INTO and Lakeflow

**Time:** 3 h · **You will be able to:** load files incrementally, choose between Auto Loader, `COPY INTO` and Lakeflow Connect, and write a bronze to gold pipeline with expectations and CDC.

---

## 1. Why this matters

"How do you ingest files that keep arriving?" and "what is the difference between a streaming table and
a materialized view?" are near certain questions for any Databricks role.

## 2. The idea

| Tool | Use it for |
|---|---|
| **Auto Loader** (`cloudFiles`) | files arriving in storage, from hundreds to billions, exactly once |
| `COPY INTO` | simpler, SQL-only, idempotent loads of a modest number of files |
| **Lakeflow Connect** | managed connectors for databases and SaaS sources |
| Structured Streaming | Kafka, Event Hubs, Delta to Delta |
| **Lakeflow Spark Declarative Pipelines** | declare the tables; the engine orders, retries and increments |

## 3. Step by step

### 3.1 Auto Loader

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/dev/bronze/_schemas/orders")
   .load("/Volumes/dev/bronze/landing/orders")
 .writeStream
   .option("checkpointLocation", "/Volumes/dev/bronze/_checkpoints/orders")
   .trigger(availableNow=True)          # process what is there, then stop
   .toTable("dev.bronze.orders"))
```

- The **checkpoint** remembers which files were processed: rerunning loads only new ones.
- The **schema location** tracks the inferred schema and its evolution.
- Values that do not fit the schema land in `_rescued_data` instead of being lost.
- `availableNow` gives batch behaviour with streaming bookkeeping: cheap scheduled ingestion.

### 3.2 COPY INTO

```sql
COPY INTO dev.bronze.orders
FROM '/Volumes/dev/bronze/landing/orders'
FILEFORMAT = JSON
COPY_OPTIONS ('mergeSchema' = 'true');
```

It skips files it already loaded.

### 3.3 Declarative pipelines

The Python module was called `dlt` ("Delta Live Tables"); it is now `pyspark.pipelines`:

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table                                   # streaming table: each input row once
def bronze_orders():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .load("/Volumes/dev/bronze/landing/orders"))

@dp.table
@dp.expect_or_drop("has_id", "order_id IS NOT NULL")
@dp.expect("positive_amount", "amount > 0")          # record violations, keep the row
def silver_orders():
    return spark.readStream.table("bronze_orders").withColumn("amount", F.col("amount").cast("decimal(10,2)"))

@dp.materialized_view                       # recomputed (incrementally when possible)
def gold_daily():
    return spark.read.table("silver_orders").groupBy("order_date").agg(F.sum("amount").alias("revenue"))
```

| | Streaming table | Materialized view |
|---|---|---|
| reads | new rows of an append-only source | the whole query, refreshed |
| good for | ingestion, CDC targets | joins and aggregations |

| Expectation | On a bad row |
|---|---|
| `expect` | keep it and count it |
| `expect_or_drop` | drop it |
| `expect_or_fail` | stop the update |

### 3.4 CDC with AUTO CDC

```python
dp.create_streaming_table("silver_customers")

dp.create_auto_cdc_flow(
    target="silver_customers",
    source="bronze_customer_changes",
    keys=["customer_id"],
    sequence_by="seq",
    apply_as_deletes=F.expr("op = 'D'"),
    except_column_list=["op", "seq"],
    stored_as_scd_type=2,
)
```

It orders by `sequence_by`, so late and duplicated events do no harm. Compare with the hand-written
`MERGE` of module 05.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| deleting a checkpoint | everything is reprocessed, or files are missed | treat it as part of the table |
| one checkpoint for two streams | corrupted progress | one per stream |
| streaming table over a source that is updated | the stream fails | materialized view, or read the change feed |
| no expectations | bad data reaches gold silently | expectations and quarantine |
| continuous pipeline for daily data | paying for idle compute | triggered updates |

## 5. Recap

- Auto Loader: checkpoint, schema location, rescued data, `availableNow`.
- Streaming table for append-only, materialized view for derived results.
- Expectations: warn, drop or fail.
- `AUTO CDC` for change feeds, SCD 1 or 2.

## 6. Check yourself

1. How does Auto Loader know which files are new?
2. A column changes type in the source. What happens?
3. When would you not use a declarative pipeline?

<details><summary>Answers</summary>

1. It records processed files in the checkpoint; it discovers them by listing the directory or from
   file notification events.
2. The value does not fit the tracked schema and goes to `_rescued_data` (or the stream stops, depending
   on the evolution mode), so nothing is lost.
3. When you need arbitrary control flow or calls to other systems between steps; use jobs with notebooks
   or Python tasks.
</details>

## 7. Practice

`labs/lab02_autoloader_landing.py`, `labs/lab03_lakeflow_pipeline.py`.
