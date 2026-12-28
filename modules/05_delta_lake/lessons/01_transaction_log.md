# Lesson 1 · The transaction log: what Delta Lake really is

<!-- delta -->

**Time:** 2 h · **You will be able to:** explain how a Delta table gives ACID guarantees on top of Parquet files, read `_delta_log`, and use history and time travel.

---

## 1. Why this matters

Databricks and Microsoft Fabric store tables as Delta by default. Every certification asks about it,
and "how does Delta Lake provide ACID transactions?" is one of the most common interview questions.

## 2. The idea

Files alone give no transactions: a failed job leaves half a dataset, readers see partial writes, and
two writers overwrite each other. A Delta table is **Parquet data files plus a log**:

```text
sales/
  part-0000-....parquet          data files, never modified in place
  _delta_log/
    00000000000000000000.json    commit 0: schema, add file A
    00000000000000000001.json    commit 1: remove A, add B        (an UPDATE)
    00000000000000000010.checkpoint.parquet    periodic summary of the log
```

The table **is** what the log says: replay the commits and you get the set of live files. A commit
either appears completely or not at all.

## 3. Step by step

### 3.1 Create a table

```python run
import json, os, tempfile
from pyspark.sql import functions as F

path = tempfile.mkdtemp() + "/sales"
sales = spark.createDataFrame(
    [(1, "Bogota", 120.0), (2, "Cali", 80.0), (3, "Bogota", 40.0)],
    "sale_id long, city string, amount double",
)
sales.coalesce(1).write.format("delta").save(path)
spark.read.format("delta").load(path).orderBy("sale_id").show()
```

<!-- result -->
```text
+-------+------+------+
|sale_id|  city|amount|
+-------+------+------+
|      1|Bogota| 120.0|
|      2|  Cali|  80.0|
|      3|Bogota|  40.0|
+-------+------+------+
```
<!-- /result -->

A helper to read what each commit did:

```python run
def commits(path):
    log = os.path.join(path, "_delta_log")
    for name in sorted(f for f in os.listdir(log) if f.endswith(".json")):
        with open(os.path.join(log, name)) as f:
            actions = [next(iter(json.loads(line))) for line in f]
        counts = {a: actions.count(a) for a in ("metaData", "add", "remove") if a in actions}
        print(name, counts)

commits(path)
```

<!-- result -->
```text
00000000000000000000.json {'metaData': 1, 'add': 1}
```
<!-- /result -->

### 3.2 An update never edits a file

```python run
spark.sql(f"UPDATE delta.`{path}` SET amount = amount * 2 WHERE city = 'Cali'")
commits(path)
spark.read.format("delta").load(path).orderBy("sale_id").show()
```

<!-- result -->
```text
00000000000000000000.json {'metaData': 1, 'add': 1}
00000000000000000001.json {'add': 1, 'remove': 1}
+-------+------+------+
|sale_id|  city|amount|
+-------+------+------+
|      1|Bogota| 120.0|
|      2|  Cali| 160.0|
|      3|Bogota|  40.0|
+-------+------+------+
```
<!-- /result -->

Commit 1 **removes** the old file and **adds** a new one holding all its rows, changed or not. The old
file stays on disk: that is what makes time travel possible.

### 3.3 History: who did what

```python run
(spark.sql(f"DESCRIBE HISTORY delta.`{path}`")
 .select("version", "operation",
         F.col("operationMetrics")["numOutputRows"].alias("rows_written"),
         F.col("operationMetrics")["numUpdatedRows"].alias("rows_updated"))
 .orderBy("version")
 .show())
```

<!-- result -->
```text
+-------+---------+------------+------------+
|version|operation|rows_written|rows_updated|
+-------+---------+------------+------------+
|      0|    WRITE|           3|        NULL|
|      1|   UPDATE|        NULL|           1|
+-------+---------+------------+------------+
```
<!-- /result -->

### 3.4 Time travel

```python run
spark.read.format("delta").option("versionAsOf", 0).load(path).orderBy("sale_id").show()
spark.sql(f"SELECT sum(amount) AS before_update FROM delta.`{path}` VERSION AS OF 0").show()
```

<!-- result -->
```text
+-------+------+------+
|sale_id|  city|amount|
+-------+------+------+
|      1|Bogota| 120.0|
|      2|  Cali|  80.0|
|      3|Bogota|  40.0|
+-------+------+------+

+-------------+
|before_update|
+-------------+
|        240.0|
+-------------+
```
<!-- /result -->

`TIMESTAMP AS OF '2026-01-31'` works the same way. `RESTORE TABLE t TO VERSION AS OF 0` adds a **new**
commit that brings back the old state; it does not erase history.

### 3.5 How the guarantees come out of the log

| Property | Mechanism |
|---|---|
| **Atomicity** | a commit is one new log file: it exists or it does not |
| **Consistency** | schema and constraints are checked before committing |
| **Isolation** | readers use one version (snapshot); writers use **optimistic concurrency** |
| **Durability** | data and log are files in cloud storage |

**Optimistic concurrency:** a writer reads version *n*, writes its new files, then tries to create
commit *n+1*. If somebody else created it first, Delta checks whether the two changes conflict
(did they touch the same files?). If not, it retries as *n+2*; if so, the write fails with a
concurrency exception and the job must run again.

### 3.6 Checkpoints and statistics

Replaying thousands of JSON files would be slow, so Delta writes a Parquet **checkpoint** periodically
and readers start from it. Each `add` action also stores per-file **min and max values**, which lets
a query skip files:

```python run
with open(os.path.join(path, "_delta_log", "00000000000000000000.json")) as f:
    add = next(json.loads(line)["add"] for line in f if line.startswith('{"add"'))
stats = json.loads(add["stats"])
print("rows:", stats["numRecords"])
print("min:", stats["minValues"])
print("max:", stats["maxValues"])
```

<!-- result -->
```text
rows: 3
min: {'sale_id': 1, 'city': 'Bogota', 'amount': 40.0}
max: {'sale_id': 3, 'city': 'Cali', 'amount': 120.0}
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| reading the folder as plain Parquet | you read removed files too: duplicates and old values | always read as `delta` |
| deleting files from the folder by hand | the log points to files that are gone | use `VACUUM` |
| assuming time travel lasts forever | `VACUUM` removes old files (default retention 7 days) | for long-term history, keep it in the data (SCD2) |
| using time travel as a backup | a dropped table takes its history with it | real backups or clones |

## 5. Recap

- Delta = immutable Parquet files + an ordered log of commits.
- Updates and deletes add and remove whole files.
- ACID comes from atomic commits, snapshot reads and optimistic concurrency.
- History and time travel are by-products of the log, limited by `VACUUM`.

## 6. Interview questions

1. How does Delta provide ACID transactions on object storage?
2. Two jobs write to the same table at once. What happens?
3. What is the difference between `RESTORE` and reading `VERSION AS OF`?

<details><summary>Answers</summary>

1. An ordered transaction log: writers add data files first and then commit atomically; readers only see
   files listed by committed versions.
2. Both write files; only one gets the next version number. The other checks for conflicts and either
   retries or fails. Appends rarely conflict; updates of the same files or partitions do.
3. Reading a version only reads. `RESTORE` makes a new commit whose live files are those of the old version.
</details>

## 7. Practice

`exercises/easy.py`: `write_table`, `latest_version`, `restore_version`.
