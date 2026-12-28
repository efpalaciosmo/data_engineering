# Lesson 4 · Performance and maintenance: small files, OPTIMIZE, clustering and VACUUM

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** recognise the small files problem and fix it, choose between partitioning, Z-order and liquid clustering, and run VACUUM without breaking readers.

---

## 1. Why this matters

"The job got slow after three months" usually means thousands of small files or files that cannot be
skipped. These are the most common performance questions on the exams and in interviews.

## 2. The idea

A query is fast when it opens **few files** and each file is **worth opening**. Two levers:

- **file size:** compact many small files into fewer big ones (`OPTIMIZE`);
- **data layout:** keep similar values in the same files, so min and max statistics exclude the rest
  (clustering).

## 3. Step by step

### 3.1 Making the problem

```python run
import tempfile
from pyspark.sql import functions as F

path = tempfile.mkdtemp() + "/events"
for i in range(8):
    spark.range(i * 100, (i + 1) * 100).withColumn("city", F.lit("Bogota" if i % 2 else "Cali")) \
        .coalesce(1).write.format("delta").mode("append").save(path)

def files():
    return spark.sql(f"DESCRIBE DETAIL delta.`{path}`").first()["numFiles"]

print("files:", files())
```

<!-- result -->
```text
files: 8
```
<!-- /result -->

Every small append, especially from streaming, adds files. Each one costs a request to storage and a
little metadata work.

### 3.2 OPTIMIZE

```python run
result = spark.sql(f"OPTIMIZE delta.`{path}`").select("metrics.numFilesAdded", "metrics.numFilesRemoved")
result.show()
print("files:", files())
```

<!-- result -->
```text
+-------------+---------------+
|numFilesAdded|numFilesRemoved|
+-------------+---------------+
|            1|              8|
+-------------+---------------+

files: 1
```
<!-- /result -->

`OPTIMIZE` rewrites data but changes no row. The old files stay until `VACUUM`.

### 3.3 VACUUM

```python run
spark.conf.set("spark.databricks.delta.retentionDurationCheck.enabled", "false")  # demo only
print("files that would be deleted:", spark.sql(f"VACUUM delta.`{path}` RETAIN 0 HOURS DRY RUN").count())
spark.sql(f"VACUUM delta.`{path}` RETAIN 0 HOURS")
try:
    spark.read.format("delta").option("versionAsOf", 0).load(path).collect()  # must read the files
except Exception:
    print("version 0 can no longer be read")
spark.conf.set("spark.databricks.delta.retentionDurationCheck.enabled", "true")
```

<!-- result -->
```text
files that would be deleted: 8
version 0 can no longer be read
```
<!-- /result -->

The default retention is **7 days**, and the safety check exists because a shorter one can delete files
that a running query or stream still needs.

### 3.4 Data layout: partitioning, Z-order, liquid clustering

| | Partitioning | Z-order | Liquid clustering |
|---|---|---|---|
| how | one folder per value | rewrite files sorted on several columns | incremental clustering, `CLUSTER BY` |
| good for | very large tables, low cardinality (date) | existing partitioned tables | most new tables |
| change the columns | rewrite the table | run again | `ALTER TABLE ... CLUSTER BY` |
| risk | too many partitions = small files | rewrites a lot each time | needs `OPTIMIZE` to run |

Databricks recommends **liquid clustering** for new tables; it cannot be combined with partitioning or
Z-order on the same table.

```python run
clustered = tempfile.mkdtemp() + "/trips"
spark.sql(f"CREATE TABLE delta.`{clustered}` (trip_id BIGINT, city STRING) USING delta CLUSTER BY (city)")
spark.sql(f"DESCRIBE DETAIL delta.`{clustered}`").select("clusteringColumns").show()
```

<!-- result -->
```text
+-----------------+
|clusteringColumns|
+-----------------+
|           [city]|
+-----------------+
```
<!-- /result -->

```sql
-- Databricks
ALTER TABLE trips CLUSTER BY (city, started_at);
ALTER TABLE trips CLUSTER BY AUTO;          -- the platform chooses (Unity Catalog managed tables)
OPTIMIZE trips;                             -- clusters the new data only
OPTIMIZE sales ZORDER BY (customer_id);     -- the older technique
```

### 3.5 Deletion vectors

Without them, deleting one row rewrites its whole file. With **deletion vectors** Delta writes a small
file that marks the deleted positions; readers filter them out and a later `OPTIMIZE` (or
`REORG TABLE ... APPLY (PURGE)`) rewrites the data. Writes get cheaper, reads slightly dearer.
Physically removing personal data needs `REORG ... PURGE` followed by `VACUUM`.

### 3.6 Fabric: the same table, different knobs

| Topic | Fabric |
|---|---|
| compaction | `OPTIMIZE`, or the Lakehouse table maintenance menu and pipeline activity |
| **V-Order** | an extra write-time sort and encoding that speeds up Power BI Direct Lake and SQL reads; costs write time |
| typical advice | bronze: write fast; gold read by Power BI: V-Order on, bigger files |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| partitioning by a high-cardinality column | millions of tiny files | cluster instead |
| `VACUUM ... RETAIN 0 HOURS` in production | running readers fail, no time travel | keep 7 days or more |
| `OPTIMIZE` after every micro-batch | the maintenance costs more than the job | schedule it, or use auto compaction |
| clustering on a column nobody filters by | no files are skipped | cluster on filter and join columns |
| expecting `DELETE` to erase data at once | it is still in old files | purge, then vacuum |

## 5. Recap

- Small files: `OPTIMIZE`, optimized writes, auto compaction.
- Skipping: statistics plus clustering; liquid clustering by default.
- `VACUUM` frees storage and ends time travel beyond the retention.
- Deletion vectors make deletes cheap and deferred.

## 6. Interview questions

1. A table has 200,000 files of 100 KB. What do you do?
2. Partitioning or liquid clustering for a 5 TB events table filtered by date and customer?
3. A user asks to be forgotten. Is `DELETE` enough?

<details><summary>Answers</summary>

1. Compact with `OPTIMIZE`, then fix the cause: fewer and larger writes, optimized writes or auto
   compaction, a longer streaming trigger, and no high-cardinality partitioning.
2. Liquid clustering on date and customer: customer has too many values to partition by, and the keys
   can change later.
3. No. The rows remain in old files (and possibly behind deletion vectors). Delete, `REORG ... PURGE`,
   then `VACUUM` once the retention allows it, and do the same for copies downstream.
</details>

## 7. Practice

`exercises/medium.py`: `create_clustered`. `exercises/delta_ops.py`: `compact`, `operations_history`.
