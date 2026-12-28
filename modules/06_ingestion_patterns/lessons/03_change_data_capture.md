# Lesson 3 · Change data capture: applying inserts, updates and deletes

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** explain where CDC records come from and apply a batch of them correctly, in the presence of duplicates, disorder and replays.

---

## 1. Why this matters

CDC is how a lakehouse stays a faithful copy of an operational database. Applying it looks like one
`MERGE`; the interview is about the three ways that `MERGE` goes wrong.

## 2. The idea

The database already writes every change to its **log**. CDC tools (Debezium, SQL Server CDC,
Lakeflow Connect) read it and emit one record per change:

```text
op | id | name  | seq          seq = a position that only increases (log sequence number)
I  | 1  | Ana   | 100
U  | 1  | Ana G | 140
D  | 2  | -     | 150
```

A change feed is a **log**, and your table is its latest state. Applying it must be correct when:
1. one batch holds several changes for the same key;
2. changes arrive out of order;
3. a batch is delivered again.

## 3. Step by step

### 3.1 The naive merge fails

```python run
import tempfile
from delta.tables import DeltaTable
from pyspark.sql import functions as F, Window

path = tempfile.mkdtemp()
spark.createDataFrame([(1, "Ana", 100), (2, "Luis", 90)], "id int, name string, seq long") \
     .write.format("delta").mode("overwrite").save(path)
changes = spark.createDataFrame(
    [("U", 1, "Ana G", 140), ("U", 1, "Ana Maria", 160), ("D", 2, None, 150), ("I", 3, "Marta", 155)],
    "op string, id int, name string, seq long")
target = DeltaTable.forPath(spark, path)
try:
    (target.alias("t").merge(changes.alias("s"), "t.id = s.id")
     .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
except Exception as e:
    print("MERGE failed:", "multiple source rows" in str(e).lower() or "DELTA_MULTIPLE_SOURCE_ROW" in str(e))
```

<!-- result -->
```text
MERGE failed: True
```
<!-- /result -->

Two source rows match the target row for id 1, so the result would depend on their order. Delta
refuses.

### 3.2 Keep the latest change per key

```python run
newest_first = Window.partitionBy("id").orderBy(F.col("seq").desc())
latest = changes.withColumn("rn", F.row_number().over(newest_first)).where("rn = 1").drop("rn")
latest.orderBy("id").show()
```

<!-- result -->
```text
+---+---+---------+---+
| op| id|     name|seq|
+---+---+---------+---+
|  U|  1|Ana Maria|160|
|  D|  2|     NULL|150|
|  I|  3|    Marta|155|
+---+---+---------+---+
```
<!-- /result -->

### 3.3 One merge, three outcomes

```python run
(target.alias("t")
 .merge(latest.alias("s"), "t.id = s.id")
 .whenMatchedDelete(condition="s.op = 'D'")
 .whenMatchedUpdate(set={"name": "s.name", "seq": "s.seq"})
 .whenNotMatchedInsert(condition="s.op != 'D'", values={"id": "s.id", "name": "s.name", "seq": "s.seq"})
 .execute())
spark.read.format("delta").load(path).orderBy("id").show()
```

<!-- result -->
```text
+---+---------+---+
| id|     name|seq|
+---+---------+---+
|  1|Ana Maria|160|
|  3|    Marta|155|
+---+---------+---+
```
<!-- /result -->

The order of the clauses matters: the first matching one wins. A delete for an unknown key inserts
nothing.

### 3.4 The replay
Now imagine yesterday's batch arrives again, holding `name = "Ana G"` at `seq = 140`. The merge above
would **overwrite newer data with older data**. The target already stores `seq` for a reason: think
what condition each matched clause needs. That is part of the exercise.

A harder case: after deleting a row, its `seq` is gone too, so an old insert could resurrect it.
Real systems keep **tombstones** (a deleted flag with its sequence) for some time.

### 3.5 Let the platform do it
In a Lakeflow pipeline on Databricks:
```python
from pyspark import pipelines as dp

dp.create_streaming_table("customers")
dp.create_auto_cdc_flow(
    target="customers", source="customers_cdc_bronze",
    keys=["id"], sequence_by="seq",
    apply_as_deletes="op = 'D'",
    except_column_list=["op", "seq"],
    stored_as_scd_type=1)          # 2 keeps history, with __START_AT and __END_AT
```
It deduplicates, orders by `sequence_by` and keeps tombstones for you (formerly `apply_changes`).

Two related ideas with similar names:

| Name | Direction |
|---|---|
| CDC | changes coming **from a source database** into the lakehouse |
| Delta change data feed (CDF) | changes going **out of a Delta table** to the next layer ([module 05 lesson 4](../../05_delta_lake/lessons/03_scd2_and_change_data_feed.md)) |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| merging the raw batch | reduce to one row per key first |
| ordering by arrival time | order by the source's sequence number |
| no sequence comparison in the merge | replays and late batches corrupt the table |
| treating delete as absence | handle the delete operation explicitly |
| no initial snapshot | CDC starts from a full copy, then applies changes after its position |

## 5. Recap
- Deduplicate by key and sequence, then merge with delete, update and insert clauses.
- Guard against stale records; remember deletes.
- `AUTO CDC` when you are on Lakeflow pipelines; hand-written `MERGE` when you need control.

## 6. Check yourself
1. Why is a log sequence number better than a timestamp for ordering?
2. A batch holds insert then delete for a new key. What should happen?
3. Which SCD type keeps the history of a customer's city?

<details><summary>Answers</summary>

1. It is unique and monotonic; timestamps collide and clocks drift.
2. After deduplication only the delete remains, and it matches nothing: no row.
3. Type 2.
</details>

## 7. Practice
`apply_cdc` in this module's [exercises](../exercises/ingest.py): the tests replay an old batch.
