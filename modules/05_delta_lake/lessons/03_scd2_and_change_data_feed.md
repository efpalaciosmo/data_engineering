# Lesson 3 · SCD type 2 with MERGE, and the change data feed

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** build an idempotent SCD type 2 load in a single `MERGE`, and process only what changed in a table with the change data feed.

---

## 1. Why this matters

"Implement SCD type 2 in PySpark" is probably the most asked hands-on question for Databricks roles.
The change data feed is how you update silver and gold without rereading everything.

## 2. The idea

One `MERGE` row can update **or** insert, not both. A changed customer needs both: close the old version
and add the new one. So the changed rows go into the source **twice**:

| staged row | `merge_key` | matches? | action |
|---|---|---|---|
| every incoming row | its `id` | yes, if the customer exists | close the current version, when something changed |
| changed rows again | NULL | never | insert the new version |

## 3. Step by step

### 3.1 The dimension and a new batch

```python run
import tempfile
from pyspark.sql import functions as F
from delta.tables import DeltaTable

path = tempfile.mkdtemp() + "/dim_customer"
spark.createDataFrame(
    [(1, "Bogota", "2026-01-01", None, True), (2, "Cali", "2026-01-01", None, True)],
    "id long, city string, valid_from string, valid_to string, is_current boolean",
).coalesce(1).write.format("delta").save(path)

batch = spark.createDataFrame(
    [(1, "Medellin", "2026-02-01"), (2, "Cali", "2026-02-01"), (3, "Pasto", "2026-02-01")],
    "id long, city string, effective string")

def show_dim():
    spark.read.format("delta").load(path).orderBy("id", "valid_from").show()

show_dim()
```

<!-- result -->
```text
+---+------+----------+--------+----------+
| id|  city|valid_from|valid_to|is_current|
+---+------+----------+--------+----------+
|  1|Bogota|2026-01-01|    NULL|      true|
|  2|  Cali|2026-01-01|    NULL|      true|
+---+------+----------+--------+----------+
```
<!-- /result -->

### 3.2 Stage the changed rows twice

```python run
current = spark.read.format("delta").load(path).where("is_current")
changed = (batch.alias("s").join(current.alias("t"), "id")
           .where("NOT (s.city <=> t.city)")
           .select("s.*"))
staged = (batch.withColumn("merge_key", F.col("id"))
          .unionByName(changed.withColumn("merge_key", F.lit(None).cast("long"))))
staged.orderBy("id", "merge_key").show()
```

<!-- result -->
```text
+---+--------+----------+---------+
| id|    city| effective|merge_key|
+---+--------+----------+---------+
|  1|Medellin|2026-02-01|     NULL|
|  1|Medellin|2026-02-01|        1|
|  2|    Cali|2026-02-01|        2|
|  3|   Pasto|2026-02-01|        3|
+---+--------+----------+---------+
```
<!-- /result -->

`<=>` is NULL-safe equality: `NULL <=> NULL` is true. Customer 1 appears twice, 2 and 3 once.

### 3.3 The single MERGE

```python run
def apply(staged):
    (DeltaTable.forPath(spark, path).alias("t")
     .merge(staged.alias("s"), "t.id = s.merge_key AND t.is_current")
     .whenMatchedUpdate(condition="NOT (t.city <=> s.city)",
                        set={"is_current": "false", "valid_to": "s.effective"})
     .whenNotMatchedInsert(values={"id": "s.id", "city": "s.city", "valid_from": "s.effective",
                                   "valid_to": "NULL", "is_current": "true"})
     .execute())

apply(staged)
show_dim()
```

<!-- result -->
```text
+---+--------+----------+----------+----------+
| id|    city|valid_from|  valid_to|is_current|
+---+--------+----------+----------+----------+
|  1|  Bogota|2026-01-01|2026-02-01|     false|
|  1|Medellin|2026-02-01|      NULL|      true|
|  2|    Cali|2026-01-01|      NULL|      true|
|  3|   Pasto|2026-02-01|      NULL|      true|
+---+--------+----------+----------+----------+
```
<!-- /result -->

- Customer 1: old version closed, new one inserted.
- Customer 2: matched but unchanged, so nothing happens.
- Customer 3: no match, inserted.

On a rerun, `changed` is empty because the current city already equals the batch, so nothing changes.

### 3.4 Change data feed

With the feed enabled, Delta records **which rows** changed in each commit.

```python run
spark.sql(f"ALTER TABLE delta.`{path}` SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
start = spark.sql(f"DESCRIBE HISTORY delta.`{path}`").agg(F.max("version")).first()[0] + 1
spark.sql(f"UPDATE delta.`{path}` SET city = 'Popayan' WHERE id = 3")
spark.sql(f"DELETE FROM delta.`{path}` WHERE id = 2")

changes = (spark.read.format("delta")
           .option("readChangeFeed", "true")
           .option("startingVersion", start)
           .load(path))
changes.select("_change_type", "id", "city", "_commit_version").orderBy("_commit_version", "_change_type").show()
```

<!-- result -->
```text
+----------------+---+-------+---------------+
|    _change_type| id|   city|_commit_version|
+----------------+---+-------+---------------+
|update_postimage|  3|Popayan|              3|
| update_preimage|  3|  Pasto|              3|
|          delete|  2|   Cali|              4|
+----------------+---+-------+---------------+
```
<!-- /result -->

An update appears twice: `update_preimage` (before) and `update_postimage` (after). A consumer
remembers the last version it processed and reads from the next one. In Structured Streaming the same
option gives a stream of changes, and the checkpoint remembers the position.

### 3.5 On Databricks: let the platform write SCD2

Lakeflow Declarative Pipelines do this from a CDC feed, including out-of-order rows:

```sql
CREATE OR REFRESH STREAMING TABLE dim_customer;

CREATE FLOW dim_customer_cdc AS AUTO CDC INTO dim_customer
FROM STREAM customer_changes
KEYS (id)
SEQUENCE BY seq
STORED AS SCD TYPE 2;
```

Know both: the hand-written `MERGE` for interviews, `AUTO CDC` for the exams and for work.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| merging on `id` without `is_current` | old versions are modified too | add `AND t.is_current` to the condition |
| comparing with `<>` | NULL changes are missed | `NOT (a <=> b)` |
| updating even when nothing changed | a new version on every run | condition on `whenMatchedUpdate` |
| enabling the feed after the changes | those changes are not available | enable it when creating the table |
| appending the change feed downstream | preimages and postimages counted as rows | filter by `_change_type`, then merge |

## 5. Recap

- SCD2 = stage changed rows twice, then one `MERGE` with a NULL-safe change condition.
- Idempotent because unchanged rows do nothing.
- The change data feed turns "what changed since version n?" into a query.

## 6. Interview questions

1. Walk through your SCD2 implementation. Why the union?
2. How do you update a gold aggregate incrementally when silver rows are updated and deleted?
3. What happens if the same batch contains two changes for one customer?

<details><summary>Answers</summary>

1. A `MERGE` source row performs one action, and a change needs two. The row with a NULL key can never
   match, so it is inserted.
2. Read the change feed, turn it into signed deltas (postimage and insert add, preimage and delete
   subtract), aggregate by the gold key and merge the deltas into gold.
3. Deduplicate by sequence if only the latest matters, or process the changes in order to keep every
   version.
</details>

## 7. Practice

`exercises/delta_ops.py`: `scd2_merge`, `enable_cdf`, `changes_between`, `gold_from_changes`.
