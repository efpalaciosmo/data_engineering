# Lesson 2 · Ingesting files: once each, whatever the schema does

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** load each file exactly once, keep bad records instead of losing them, and decide how a schema may change.

---

## 1. Why this matters

Files from other teams and vendors are the most common source. They gain columns, change types and
contain broken lines, usually on a Friday.

## 2. The idea

Two problems, two tools:

| Problem | Tool |
|---|---|
| which files have I already loaded? | a **checkpoint** (Structured Streaming, Auto Loader) or load history (`COPY INTO`) |
| what if the content is not what I expect? | an explicit schema, a place for what does not fit, and a rule for new columns |

Bronze keeps the data as it arrived (plus `_source_file` and `_ingested_at`), so you can always
reprocess. Cleaning happens in silver.

## 3. Step by step

### 3.1 Files that do not match

```python run
import tempfile
from pyspark.sql import functions as F

base = tempfile.mkdtemp()
with open(f"{base}/orders.json", "w") as f:
    f.write('{"order_id": 1, "amount": 10.5}\n')
    f.write('{"order_id": 2, "amount": "ten"}\n')            # wrong type
    f.write('{"order_id": 3, "amount": 7.0, "coupon": "A"}\n')  # new column
    f.write('{"order_id": 4, "amou\n')                        # truncated line

schema = "order_id long, amount double, _corrupt string"
df = (spark.read.schema(schema)
      .option("columnNameOfCorruptRecord", "_corrupt")
      .json(f"{base}/orders.json"))
df.show(truncate=40)
```

<!-- result -->
```text
+--------+------+--------------------------------+
|order_id|amount|                        _corrupt|
+--------+------+--------------------------------+
|       1|  10.5|                            NULL|
|       2|  NULL|{"order_id": 2, "amount": "ten"}|
|       3|   7.0|                            NULL|
|    NULL|  NULL|           {"order_id": 4, "amou|
+--------+------+--------------------------------+
```
<!-- /result -->

Note what happened: the broken and the mistyped lines kept their raw text in `_corrupt`, but the new
column `coupon` **disappeared without a word**. An explicit schema protects types and hides additions.

### 3.2 Route instead of dropping

```python run
rows = df.cache()          # Spark requires this before filtering only on the corrupt column
good = rows.where(F.col("_corrupt").isNull()).drop("_corrupt")
bad = rows.where(F.col("_corrupt").isNotNull()).select("_corrupt", F.current_date().alias("load_date"))
print("good:", good.count(), "| quarantined:", bad.count())
```

<!-- result -->
```text
good: 2 | quarantined: 2
```
<!-- /result -->

### 3.3 Schema enforcement and evolution in Delta

```python run
table = f"{base}/bronze"
good.write.format("delta").save(table)

more = spark.createDataFrame([(5, 3.0, "B")], "order_id long, amount double, coupon string")
try:
    more.write.format("delta").mode("append").save(table)
except Exception as e:
    print("rejected:", type(e).__name__)

more.write.format("delta").mode("append").option("mergeSchema", "true").save(table)
spark.read.format("delta").load(table).orderBy("order_id").show()
```

<!-- result -->
```text
rejected: AnalysisException
+--------+------+------+
|order_id|amount|coupon|
+--------+------+------+
|       1|  10.5|  NULL|
|       3|   7.0|  NULL|
|       5|   3.0|     B|
+--------+------+------+
```
<!-- /result -->

Enforcement is the default: a wrong shape fails loudly. Evolution is something you switch on, for one
write, knowing why.

### 3.4 Auto Loader, the Databricks way
```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", checkpoint)      # remembers the inferred schema
   .option("cloudFiles.schemaHints", "order_id long, amount double")
   .load("/Volumes/main/bronze/landing/orders")
   .withColumn("_source_file", F.col("_metadata.file_path"))
   .writeStream
   .option("checkpointLocation", checkpoint)
   .option("mergeSchema", "true")
   .trigger(availableNow=True)
   .toTable("main.bronze.orders"))
```

| `cloudFiles.schemaEvolutionMode` | A new column appears |
|---|---|
| `addNewColumns` (default without a schema) | the stream **fails**, records the new schema, and the restart continues: give the job retries |
| `rescue` | schema unchanged, the value goes to `_rescued_data` |
| `failOnNewColumns` | fails until someone decides |
| `none` (default with a schema) | ignored |

`_rescued_data` holds what did not fit (new columns, type or case mismatches), so nothing is lost.
Files are found by **directory listing** or, better at scale, by **file events**.

### 3.5 `COPY INTO`, and when to use which
```sql
COPY INTO main.bronze.orders
FROM '/Volumes/main/bronze/landing/orders'
FILEFORMAT = JSON
COPY_OPTIONS ('mergeSchema' = 'true');     -- files already loaded are skipped
```

| Use | When |
|---|---|
| `COPY INTO` | SQL, thousands of files, occasionally reload a subset |
| Auto Loader | millions of files, continuous arrival, evolving schema |
| managed connector (Lakeflow Connect) | databases and SaaS applications, no code |

In Fabric the same jobs are done by a Copy activity or Copy job, `COPY INTO` in the Warehouse, event
triggers, or Spark ([module 11 lesson 2](../../11_microsoft_fabric/lessons/02_ingest_and_transform.md)).

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| relying on inferred types in production | give a schema or schema hints |
| `DROPMALFORMED` to "clean" data | you lose records silently; quarantine them |
| deleting the checkpoint to fix a problem | everything is loaded again; understand the error first |
| overwriting a landing file with new content under the same name | treat files as immutable |
| millions of tiny files | have the producer batch; compact downstream |

## 5. Recap
- Checkpoint or load history gives once-per-file.
- Explicit schema, quarantine for bad rows, a deliberate rule for new columns.
- Bronze is raw and traceable; fix data in silver.

## 6. Check yourself
1. With an explicit schema, where do extra fields go?
2. Why does Auto Loader's default mode fail the stream on a new column, and why is that fine?
3. A vendor resends yesterday's file with a new name. What protects you?

<details><summary>Answers</summary>

1. They are dropped, unless rescued data or schema evolution is configured.
2. To restart with the updated schema; with job retries it recovers by itself and you still get a signal.
3. Not the checkpoint (it is a new file). Deduplicate on a business key when writing silver.
</details>

## 7. Practice
- `ingest_new_files` in this module's [exercises](../exercises/ingest.py) (container: `make box`).
- Upload two files to a Free Edition volume and run Auto Loader twice; then add a column.
