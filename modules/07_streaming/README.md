# Module 07 · Streaming: Structured Streaming, event time, and stream algorithms

> **Goal:** build streaming pipelines that are correct under late and duplicate data, know when
> streaming is (and isn't) worth it, and understand the classic stream algorithms from MMDS ch. 4
> (Bloom filters, counting distinct elements, sampling) that power `approx_count_distinct` and friends.

**Time:** ~12 h · **Runs locally** (rate/file sources; Redpanda via `make up` for project 3).

## 1. Theory

### 1.1 Do you even need streaming?
Most "real-time" requests are satisfied by **incremental batch** every 5–15 minutes
(`trigger(availableNow=True)` on a schedule). True streaming pays off for latency in seconds,
continuous event volumes, or operational use cases (fraud, IoT alerts). Be ready to argue this
trade-off in interviews: cost, complexity and on-call burden versus latency.

### 1.2 Structured Streaming model
A stream is an **unbounded table**; each micro-batch appends rows; your query is incremental over it.
- **Sources:** Kafka/Event Hubs (Kafka endpoint), files/Auto Loader, Delta tables, rate (testing).
- **Sinks:** Delta, Kafka, `foreachBatch` (arbitrary batch code per micro-batch, e.g. MERGE), console/memory.
- **Output modes:** append (only finalized rows), update (changed aggregates), complete (whole result).
- **Triggers:** default micro-batch ASAP, `processingTime="1 minute"`, `availableNow=True`
  (drain and stop), real-time mode (Databricks, lowest latency).
- **Checkpoint:** offsets + state; it *is* the job's identity. Changing the query in incompatible ways
  requires a new checkpoint (and a plan for backfilling).

### 1.3 Event time, late data and watermarks
Processing time is when Spark sees the event; **event time** is when it happened. Aggregations by
event-time **windows**: tumbling (`window(ts, "10 minutes")`), sliding (`window(ts, "10 minutes",
"5 minutes")`) and session windows (`session_window(ts, "5 minutes")`).
A **watermark** (`withWatermark("ts", "10 minutes")`) = max event time seen − delay. Windows ending
before the watermark are finalized (emitted in append mode) and their state is dropped; events older
than the watermark are discarded. Without a watermark, state grows forever.

### 1.4 Exactly-once
Replayable source + checkpointed offsets + idempotent sink = exactly-once. The Delta sink is
idempotent per batch id. In `foreachBatch`, make your write idempotent yourself (MERGE, or
`txnAppId`/`txnVersion` options on Delta writes). Deduplicate with
`dropDuplicatesWithinWatermark(["event_id"])`.

### 1.5 Stream algorithms (MMDS ch. 4)
When you can't store the stream, keep a small **sketch**:
- **Sampling:** reservoir sampling keeps a uniform sample of size *k* from a stream of unknown length.
  Sample by *key* (hash) when the question is per-user.
- **Bloom filter:** "have I seen x?" with no false negatives. With *n* items, *m* bits and *k* hash
  functions the false-positive rate is ≈ (1 − e^(−kn/m))^k, minimized at k = (m/n)·ln 2.
  Used by Delta/Parquet (Bloom filter indexes), joins (runtime filters), and dedup.
- **Counting distinct (Flajolet–Martin → HyperLogLog):** hash each item, track the maximum number of
  trailing zeros (FM) or leading zeros per register (HLL); combine registers with a harmonic mean.
  Standard error ≈ 1.04/√m. This is what `approx_count_distinct` and `hll_sketch_agg` use, and why
  sketches can be **merged** across partitions and days.
- **Moments / DGIM / decaying windows:** read them in MMDS 4.5–4.7 for the theory.

## 2. Exercises
`exercises/streaming.py` (Spark):
1. `windowed_counts(events, window, watermark)` – event-time tumbling counts with a watermark.
2. `run_upsert_stream(spark, source_path, target_path, checkpoint, key, ts_col)` – stream a Delta
   table into another with `foreachBatch` + MERGE (latest by `ts_col` wins).

`exercises/sketches.py` (pure Python, MMDS ch. 4):
3. `reservoir_sample(stream, k, rng)`
4. `BloomFilter(m, k)` with `add` / `__contains__` and the theoretical FPR.
5. `HyperLogLog(p)` with `add`, `count`, `merge`.

## 3. Resources
- MMDS ch. 4 "Mining Data Streams" ([book](http://www.mmds.org/), [slides](http://www.mmds.org/#ver21))
- [Structured Streaming programming guide](https://spark.apache.org/docs/latest/streaming/index.html)
- [Azure Databricks: Structured Streaming concepts](https://learn.microsoft.com/azure/databricks/structured-streaming/concepts) · [Watermarks](https://learn.microsoft.com/azure/databricks/structured-streaming/watermarks) · [Event Hubs](https://learn.microsoft.com/azure/databricks/connect/streaming/kafka)
- Fabric Real-Time Intelligence (covered in module 11): Eventstream, Eventhouse, KQL windowing.
- Flajolet et al. (2007), *HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm*.

## 4. Certification mapping
DP-750: Spark Structured Streaming, Event Hubs ingestion, stream processing. DP-700: streaming
engine choice (Eventstream / Spark / KQL), windowing functions, processing streaming data.
Databricks Pro §1–2 (streaming, stateful operations), Associate §2.
