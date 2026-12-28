# Lesson 2 · Writing data: schema enforcement, DELETE, UPDATE and MERGE

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** append and overwrite safely, evolve a schema on purpose, write any upsert with `MERGE`, apply a CDC feed, and make a load safe to rerun.

---

## 1. Why this matters

Loading data is mostly "insert the new, update the changed, delete the removed", and a pipeline will be
run twice sooner or later. `MERGE` is the tool, and interviewers ask you to write it.

## 2. The idea

| You need | Use |
|---|---|
| add rows | `append` |
| replace everything | `overwrite` |
| replace one slice (a day, a country) | `overwrite` with `replaceWhere` |
| update or delete by condition | `UPDATE`, `DELETE` |
| upsert by key, apply changes | `MERGE INTO` |

## 3. Step by step

### 3.1 Schema enforcement and evolution

```python run
import tempfile
from pyspark.sql import functions as F

path = tempfile.mkdtemp() + "/customers"
schema = "id long, name string, city string"
spark.createDataFrame([(1, "Ana", "Bogota"), (2, "Luis", "Cali")], schema).coalesce(1) \
    .write.format("delta").save(path)

extra = spark.createDataFrame([(3, "Marta", "Cali", "gold")], schema + ", tier string")
try:
    extra.write.format("delta").mode("append").save(path)
except Exception as e:
    print("rejected:", type(e).__name__)
```

<!-- result -->
```text
rejected: AnalysisException
```
<!-- /result -->

The write fails instead of silently changing the table. When the new column is wanted, say so:

```python run
extra.write.format("delta").mode("append").option("mergeSchema", "true").save(path)
spark.read.format("delta").load(path).orderBy("id").show()
```

<!-- result -->
```text
+---+-----+------+----+
| id| name|  city|tier|
+---+-----+------+----+
|  1|  Ana|Bogota|NULL|
|  2| Luis|  Cali|NULL|
|  3|Marta|  Cali|gold|
+---+-----+------+----+
```
<!-- /result -->

Old rows get NULL in the new column. No file was rewritten.

### 3.2 DELETE and UPDATE

```python run
spark.sql(f"UPDATE delta.`{path}` SET tier = 'standard' WHERE tier IS NULL")
spark.sql(f"DELETE FROM delta.`{path}` WHERE id = 2")
spark.read.format("delta").load(path).orderBy("id").show()
```

<!-- result -->
```text
+---+-----+------+--------+
| id| name|  city|    tier|
+---+-----+------+--------+
|  1|  Ana|Bogota|standard|
|  3|Marta|  Cali|    gold|
+---+-----+------+--------+
```
<!-- /result -->

### 3.3 MERGE: the upsert

```python run
from delta.tables import DeltaTable

updates = spark.createDataFrame(
    [(1, "Ana", "Medellin", "gold"), (4, "Sara", "Pasto", "standard")], schema + ", tier string")

def upsert(changes):
    (DeltaTable.forPath(spark, path).alias("t")
     .merge(changes.alias("s"), "t.id = s.id")
     .whenMatchedUpdateAll()
     .whenNotMatchedInsertAll()
     .execute())

def show_table():
    spark.read.format("delta").load(path).orderBy("id").show()

upsert(updates)
show_table()
```

<!-- result -->
```text
+---+-----+--------+--------+
| id| name|    city|    tier|
+---+-----+--------+--------+
|  1|  Ana|Medellin|    gold|
|  3|Marta|    Cali|    gold|
|  4| Sara|   Pasto|standard|
+---+-----+--------+--------+
```
<!-- /result -->

Run it again and the table does not change: `MERGE` on a key is **idempotent**, while a second
`append` would have duplicated the rows.

```python run
upsert(updates)
show_table()
```

<!-- result -->
```text
+---+-----+--------+--------+
| id| name|    city|    tier|
+---+-----+--------+--------+
|  1|  Ana|Medellin|    gold|
|  3|Marta|    Cali|    gold|
|  4| Sara|   Pasto|standard|
+---+-----+--------+--------+
```
<!-- /result -->

In SQL:

```sql
MERGE INTO customers AS t
USING updates AS s ON t.id = s.id
WHEN MATCHED AND t.city <> s.city THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE THEN DELETE;   -- only if the source is a FULL extract
```

### 3.4 The error everybody meets: several source rows for one target row

```python run
twice = spark.createDataFrame(
    [(1, "Ana", "Cali", "gold"), (1, "Ana", "Tunja", "gold")], schema + ", tier string")
try:
    upsert(twice)
except Exception as e:
    print("multiple source rows matched:", "DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE" in str(e))
```

<!-- result -->
```text
multiple source rows matched: True
```
<!-- /result -->

Delta cannot know which of the two should win. **Deduplicate the source first**, keeping the latest row
per key by a sequence column.

### 3.5 Applying a CDC feed

A change feed carries inserts (`I`), updates (`U`) and deletes (`D`), possibly several per key and out
of order. Reduce it to the last change per key, then merge:

```python run
from pyspark.sql import Window

feed = spark.createDataFrame(
    [(4, "Sara", "Ipiales", "standard", "U", 3), (4, "Sara", "Neiva", "standard", "U", 2),
     (1, "Ana", "Medellin", "gold", "D", 5), (5, "Juan", "Cali", "standard", "I", 1)],
    schema + ", tier string, op string, seq int")

w = Window.partitionBy("id").orderBy(F.desc("seq"))
latest = feed.withColumn("rn", F.row_number().over(w)).where("rn = 1").drop("rn")

columns = {c: f"s.{c}" for c in ["id", "name", "city", "tier"]}
(DeltaTable.forPath(spark, path).alias("t")
 .merge(latest.alias("s"), "t.id = s.id")
 .whenMatchedDelete(condition="s.op = 'D'")
 .whenMatchedUpdate(set=columns)
 .whenNotMatchedInsert(condition="s.op <> 'D'", values=columns)
 .execute())
show_table()
```

<!-- result -->
```text
+---+-----+-------+--------+
| id| name|   city|    tier|
+---+-----+-------+--------+
|  3|Marta|   Cali|    gold|
|  4| Sara|Ipiales|standard|
|  5| Juan|   Cali|standard|
+---+-----+-------+--------+
```
<!-- /result -->

In a real pipeline also store `seq` in the target and update only when `s.seq > t.seq`, so a late batch
cannot bring old values back.

### 3.6 Overwriting one slice

```python run
path2 = tempfile.mkdtemp() + "/daily"
days = "day string, amount int"
spark.createDataFrame([("2026-01-01", 10), ("2026-01-02", 20)], days).coalesce(1) \
    .write.format("delta").save(path2)

fixed = spark.createDataFrame([("2026-01-02", 25)], days)
(fixed.write.format("delta").mode("overwrite")
 .option("replaceWhere", "day = '2026-01-02'").save(path2))
spark.read.format("delta").load(path2).orderBy("day").show()
```

<!-- result -->
```text
+----------+------+
|       day|amount|
+----------+------+
|2026-01-01|    10|
|2026-01-02|    25|
+----------+------+
```
<!-- /result -->

`replaceWhere` is another idempotent pattern: reload a day as often as you like.

### 3.7 Constraints

```python run
spark.sql(f"ALTER TABLE delta.`{path2}` ADD CONSTRAINT positive CHECK (amount > 0)")
try:
    spark.createDataFrame([("2026-01-03", -1)], days).write.format("delta").mode("append").save(path2)
except Exception as e:
    print("rejected:", "CHECK constraint" in str(e))
```

<!-- result -->
```text
rejected: True
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `append` in a job that can be retried | duplicates | `MERGE` or `replaceWhere` |
| source with duplicate keys | `MERGE` fails | deduplicate by key and sequence first |
| `WHEN NOT MATCHED BY SOURCE DELETE` with an incremental source | most of the table is deleted | only with a full extract |
| `mergeSchema` everywhere | a typo becomes a new column | evolve on purpose, per table |
| `ON` condition without a partition or cluster column on a huge table | every file is scanned | add the column to the condition |

## 5. Recap

- Schema is enforced unless you opt into evolution.
- `MERGE` needs at most one source row per key.
- CDC: deduplicate by sequence, then delete, update or insert.
- Idempotency: `MERGE` or `replaceWhere`, never a blind append.

## 6. Interview questions

1. How do you make a daily load safe to rerun?
2. Your `MERGE` fails saying multiple source rows matched. Why, and what do you do?
3. How do you handle deletes from the source system?

<details><summary>Answers</summary>

1. Overwrite the day's slice with `replaceWhere`, or `MERGE` on the business key.
2. The source has several rows per key. Keep one with `row_number()` ordered by the change sequence.
3. With CDC, delete (or flag) on `op = 'D'`. Without CDC, compare with a full extract
   (`WHEN NOT MATCHED BY SOURCE`) or keep soft delete columns in the source.
</details>

## 7. Practice

`exercises/easy.py`: `delete_rows`, `raise_prices`. `exercises/medium.py`: all of it.
`exercises/delta_ops.py`: `upsert`, `append_with_schema_evolution`.
