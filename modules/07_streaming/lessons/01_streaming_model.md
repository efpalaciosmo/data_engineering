# Lesson 1 · The streaming model: an unbounded table

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** run a stream that processes each file once, explain what the checkpoint does, and choose trigger and output mode.

---

## 1. Why this matters

Most "real time" requirements are met by processing only what is new, every few minutes. Structured
Streaming does that bookkeeping for you, so the same code serves a nightly load and a continuous one.

## 2. The idea

A stream is a table that only grows. You write an ordinary DataFrame query over it; Spark runs it
again and again over the new rows (**micro-batches**) and remembers where it stopped.

```text
source ──> offsets to read ──> your query (+ state) ──> sink ──> commit
             └──────────────── all recorded in the checkpoint ──────────┘
```

| Part | Choices |
|---|---|
| source | files (Auto Loader on Databricks), Delta table, Kafka / Event Hubs, `rate` (testing) |
| sink | Delta, Kafka, `foreachBatch` (any code), `memory` and `console` (testing) |
| trigger | default (as fast as possible), `processingTime="1 minute"`, `availableNow=True` (drain and stop) |
| output mode | `append` (final rows only), `update` (changed rows), `complete` (the whole result) |

## 3. Step by step

### 3.1 A stream over files

```python run
import json, os, tempfile
from pyspark.sql import functions as F

base = tempfile.mkdtemp()
landing, bronze, checkpoint = f"{base}/landing", f"{base}/bronze", f"{base}/checkpoint"
os.makedirs(landing)

def land(name, rows):
    with open(f"{landing}/{name}.json", "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))

def ingest():
    stream = (spark.readStream
              .schema("order_id long, amount double")          # streams need an explicit schema
              .json(landing)
              .withColumn("source_file", F.col("_metadata.file_name")))
    query = (stream.writeStream.format("delta")
             .option("checkpointLocation", checkpoint)
             .trigger(availableNow=True)
             .start(bronze))
    query.awaitTermination()
    return sum(p["numInputRows"] for p in query.recentProgress)

land("day1", [{"order_id": 1, "amount": 50.0}, {"order_id": 2, "amount": 20.0}])
print("rows processed:", ingest())
spark.read.format("delta").load(bronze).orderBy("order_id").show()
```

<!-- result -->
```text
rows processed: 2
+--------+------+-----------+
|order_id|amount|source_file|
+--------+------+-----------+
|       1|  50.0|  day1.json|
|       2|  20.0|  day1.json|
+--------+------+-----------+
```
<!-- /result -->

A new file arrives. Only it is read:

```python run
land("day2", [{"order_id": 3, "amount": 75.0}])
print("rows processed:", ingest())
print("rows processed again with nothing new:", ingest())
spark.read.format("delta").load(bronze).orderBy("order_id").show()
```

<!-- result -->
```text
rows processed: 1
rows processed again with nothing new: 0
+--------+------+-----------+
|order_id|amount|source_file|
+--------+------+-----------+
|       1|  50.0|  day1.json|
|       2|  20.0|  day1.json|
|       3|  75.0|  day2.json|
+--------+------+-----------+
```
<!-- /result -->

This is "incremental batch": schedule it and you have an efficient load without tracking files yourself.

### 3.2 The checkpoint is the job's memory

```python run
print(sorted(n for n in os.listdir(checkpoint) if not n.startswith(".")))
```

<!-- result -->
```text
['commits', 'metadata', 'offsets', 'sources']
```
<!-- /result -->

`offsets` records what each batch planned to read, `commits` which batches finished. After a crash
the unfinished batch is replayed from the same offsets, and the Delta sink ignores a batch id it has
already written. Replayable source, checkpoint and idempotent sink together give **exactly once**.

Lose the checkpoint and the stream starts from zero:

```python run
checkpoint = f"{base}/checkpoint_new"
print("rows processed:", ingest())
print("rows in bronze:", spark.read.format("delta").load(bronze).count())
```

<!-- result -->
```text
rows processed: 3
rows in bronze: 6
```
<!-- /result -->

Every row is now there twice. Treat a checkpoint as part of the table: one per stream and target,
never shared, never deleted casually. Changing the grouping or the number of state partitions also
needs a new checkpoint, and a plan for the data already written.

### 3.3 Output modes

An aggregation has no "final" rows unless something says when they are final (lesson 2), so
`append` is rejected:

```python run
counts = (spark.readStream.schema("order_id long, amount double").json(landing)
          .groupBy((F.col("amount") > 30).alias("big")).count())
try:
    counts.writeStream.format("memory").queryName("bad").outputMode("append").start()
except Exception as e:
    print(type(e).__name__)

query = (counts.writeStream.format("memory").queryName("sizes")
         .outputMode("complete").trigger(availableNow=True).start())
query.awaitTermination()
spark.table("sizes").orderBy("big").show()
```

<!-- result -->
```text
AnalysisException
+-----+-----+
|  big|count|
+-----+-----+
|false|    1|
| true|    2|
+-----+-----+
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| no `checkpointLocation` | error, or progress lost on restart | always set it, in durable storage |
| two streams sharing a checkpoint | corrupted progress | one per query |
| running 24/7 for hourly data | paying for an idle cluster | `availableNow` on a schedule |
| `complete` mode on a growing result | memory and time grow without end | `update` with `foreachBatch`, or watermarks |

## 5. Recap

- A stream is an append only table; your query is incremental over it.
- The checkpoint is the progress; the sink must tolerate replays.
- `availableNow` turns a stream into an incremental batch job.

## 6. Check yourself

1. A job crashes after writing a batch but before committing it. Are rows duplicated in Delta?
2. When would you choose `processingTime="1 minute"` over an hourly `availableNow`?
3. Why must a streaming source have a declared schema?

<details><summary>Answers</summary>

1. No. The batch is replayed with the same id and the Delta sink skips what it already wrote.
2. When consumers need data within minutes and the cost of an always running cluster is justified.
3. Inference would look only at the files present at start; later files could differ and break the
   job or be misread. (Auto Loader infers and tracks schema changes for you.)
</details>

## 7. Practice

Exercise `running_counts` in [`exercises/pipelines.py`](../exercises/pipelines.py).
