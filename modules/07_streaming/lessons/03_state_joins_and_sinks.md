# Lesson 3 · Deduplication, joins, `foreachBatch` and operations

<!-- delta -->

**Time:** 3 h · **You will be able to:** remove duplicate events, enrich and join streams, write any sink safely, and read a stream from Kafka or Event Hubs.

---

## 1. Why this matters

Sources deliver **at least once**, events need dimension data, and half of the targets are not plain
appends. These are the parts of streaming interviews that go past "what is a watermark".

## 2. The idea

| Operation | State it keeps | Bounded by |
|---|---|---|
| filter, select, stream-static join | none | |
| windowed aggregation | one row per open window and key | watermark |
| deduplication | the keys seen | watermark |
| stream-stream join | rows of both sides waiting for a match | watermarks **and** a time condition |
| `foreachBatch` | none of its own | |

## 3. Step by step

### 3.1 Deduplicate

```python run
import json, os, tempfile
from pyspark.sql import functions as F

base = tempfile.mkdtemp()

def land(folder, name, rows):
    os.makedirs(f"{base}/{folder}", exist_ok=True)
    with open(f"{base}/{folder}/{name}.json", "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))

def stream(folder, schema):
    return spark.readStream.schema(schema).json(f"{base}/{folder}")

def drain(df, name):
    query = (df.writeStream.format("delta").option("checkpointLocation", f"{base}/ck_{name}")
             .trigger(availableNow=True).start(f"{base}/{name}"))
    query.awaitTermination()
    return spark.read.format("delta").load(f"{base}/{name}")

land("events", "a", [
    {"event_id": "e1", "ts": "2027-01-05T10:00:00Z"},
    {"event_id": "e2", "ts": "2027-01-05T10:01:00Z"},
    {"event_id": "e1", "ts": "2027-01-05T10:00:00Z"},      # sent twice
])
unique = (stream("events", "event_id string, ts timestamp")
          .withWatermark("ts", "10 minutes")
          .dropDuplicatesWithinWatermark(["event_id"]))
drain(unique, "dedup").select("event_id").orderBy("event_id").show()
```

<!-- result -->
```text
+--------+
|event_id|
+--------+
|      e1|
|      e2|
+--------+
```
<!-- /result -->

`dropDuplicatesWithinWatermark` remembers a key only as long as a duplicate could still arrive in
time. `dropDuplicates(["event_id"])` without the event time column in the list keeps every key forever.

### 3.2 Stream-static join: enrich

```python run
products = spark.createDataFrame([(1, "Books"), (2, "Games")], "product_id long, category string")
land("sales", "a", [{"product_id": 1, "qty": 2}, {"product_id": 2, "qty": 1}, {"product_id": 9, "qty": 4}])

enriched = stream("sales", "product_id long, qty long").join(F.broadcast(products), "product_id", "left")
drain(enriched, "enriched").orderBy("product_id").show()
```

<!-- result -->
```text
+----------+---+--------+
|product_id|qty|category|
+----------+---+--------+
|         1|  2|   Books|
|         2|  1|   Games|
|         9|  4|    NULL|
+----------+---+--------+
```
<!-- /result -->

No state, and a left join keeps the unknown product instead of losing the sale. If the static side is
a Delta table, each micro-batch sees its current version.

### 3.3 Stream-stream join

Orders matched with a payment made within 15 minutes:

```python run
land("orders", "a", [{"order_id": 1, "ordered_at": "2027-01-05T10:00:00Z"},
                     {"order_id": 2, "ordered_at": "2027-01-05T10:05:00Z"}])
land("payments", "a", [{"paid_order": 1, "paid_at": "2027-01-05T10:04:00Z"},
                       {"paid_order": 2, "paid_at": "2027-01-05T11:00:00Z"}])   # too late

orders = stream("orders", "order_id long, ordered_at timestamp").withWatermark("ordered_at", "30 minutes")
payments = stream("payments", "paid_order long, paid_at timestamp").withWatermark("paid_at", "30 minutes")

matched = orders.join(payments, F.expr("""
    order_id = paid_order AND
    paid_at BETWEEN ordered_at AND ordered_at + INTERVAL 15 MINUTES"""))
drain(matched, "matched").select("order_id").show()
```

<!-- result -->
```text
+--------+
|order_id|
+--------+
|       1|
+--------+
```
<!-- /result -->

The time condition is what lets Spark forget: without it every order would wait for a payment
forever. An outer join emits the unmatched order only once the watermarks prove no match can come.

### 3.4 `foreachBatch`: batch code per micro-batch

Use it to `MERGE`, to write two targets, or to reach a sink that has no streaming writer. Spark may
call it **again with the same batch** after a failure, so what you do inside must be idempotent.
Compare an append with and without the transaction options:

```python run
batch = spark.createDataFrame([(1, 10.0)], "order_id long, amount double")

def write(df, path, safe):
    writer = df.write.format("delta").mode("append")
    if safe:
        writer = writer.option("txnAppId", "orders-stream").option("txnVersion", 7)
    writer.save(path)

for safe in (False, True):
    path = f"{base}/replay_{safe}"
    write(batch, path, safe)
    write(batch, path, safe)          # the replay
    print("with txn options:" if safe else "plain append:    ", spark.read.format("delta").load(path).count(), "rows")
```

<!-- result -->
```text
plain append:     2 rows
with txn options: 1 rows
```
<!-- /result -->

Inside a real stream the version is the `batch_id` that `foreachBatch` passes you:

```python
def upsert(batch_df, batch_id):
    batch_df.write.format("delta").mode("append") \
        .option("txnAppId", "orders-stream").option("txnVersion", batch_id).save(path)

stream_df.writeStream.foreachBatch(upsert).option("checkpointLocation", ck).start()
```

For a `MERGE`, make the statement itself idempotent: deduplicate the batch by key first, and update
only when the incoming row is newer. An additive update (`total = total + s.amount`) is **not** safe
to replay.

### 3.5 Kafka and Event Hubs (not runnable here)

Event Hubs speaks the Kafka protocol on port 9093.

```python
raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "<namespace>.servicebus.windows.net:9093")
       .option("subscribe", "<event hub>")
       .option("kafka.security.protocol", "SASL_SSL")
       .option("kafka.sasl.mechanism", "PLAIN")        # or OAUTHBEARER with a managed identity
       .option("kafka.sasl.jaas.config", jaas_from_secret_scope)
       .option("startingOffsets", "earliest")          # only used when there is no checkpoint
       .option("maxOffsetsPerTrigger", 100_000)        # limits each batch
       .load())

events = raw.select(F.col("key").cast("string"),
                    F.from_json(F.col("value").cast("string"), schema).alias("e"),
                    "partition", "offset", "timestamp")
```

`key` and `value` arrive as bytes. **Partitions** set the parallelism and are the unit of ordering:
events with the same key go to the same partition and stay in order; across partitions there is no
order. Store the raw value in bronze so a parsing mistake can be replayed. Locally, the Redpanda
broker of `make up` speaks the same protocol
([project 3](../../../projects/p3_streaming_events/README.md)).

### 3.6 Operating a stream

| Look at (`query.lastProgress`, Spark UI) | Meaning when it grows |
|---|---|
| `batchDuration` above the trigger interval | falling behind |
| source lag (offsets behind latest) | consumers cannot keep up: more partitions, bigger cluster, lower `maxOffsetsPerTrigger` per batch only spreads it |
| `stateOperators.numRowsTotal` | watermark missing or too long |
| `eventTime.watermark` stuck | one input or partition stopped sending newer events |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| stream-stream join without a time bound | state grows forever | watermarks and a range condition |
| non idempotent `foreachBatch` | duplicates after a retry | `txnAppId`/`txnVersion` or a safe `MERGE` |
| `MERGE` with duplicate keys in the batch | error or wrong winner | deduplicate first |
| assuming global ordering in Kafka | wrong "latest" value | order by a sequence column per key |

## 5. Recap

- State is what costs; watermarks and time conditions bound it.
- `foreachBatch` gives you batch power and makes idempotency your job.
- Order exists per partition, not per topic.

## 6. Check yourself

1. Why does a stream-stream left outer join delay the unmatched rows?
2. A `foreachBatch` sends an email per order. What goes wrong?
3. The watermark of a job reading 8 partitions stopped advancing. First suspicion?

<details><summary>Answers</summary>

1. A matching row could still arrive; only the watermark proves it cannot.
2. Replays send it again. Record sent ids in a table and check it, or accept at least once.
3. A source that stopped sending newer event times (with several streams, the slowest holds the
   global watermark back).
</details>

## 7. Practice

`dedup_events`, `enrich_sales`, `match_payments` and `route_orders` in
[`exercises/pipelines.py`](../exercises/pipelines.py);
`run_upsert_stream` in [`exercises/streaming.py`](../exercises/streaming.py).
