# Module 07 · Streaming: Structured Streaming, event time, and stream algorithms

> **Goal:** build streaming pipelines that are correct under late and duplicate data, know when
> streaming is (and isn't) worth it, and understand the classic stream algorithms from MMDS ch. 4
> (Bloom filters, counting distinct elements, sampling) that power `approx_count_distinct` and friends.

**Time:** ~12 h · **Runs locally** (rate/file sources; Redpanda via `make up` for project 3).

## 1. Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [The streaming model](lessons/01_streaming_model.md) | 2.5 h | process each file once; checkpoints, triggers, output modes |
| 2 | [Event time and watermarks](lessons/02_event_time_and_watermarks.md) | 2.5 h | windows and late data |
| 3 | [State, joins and sinks](lessons/03_state_joins_and_sinks.md) | 3 h | dedup, stream joins, `foreachBatch`, Kafka and Event Hubs |
| 4 | [Stream algorithms](lessons/04_stream_algorithms.md) | 2.5 h | reservoir sampling, Bloom filters, HyperLogLog (MMDS ch. 4) |

The examples run on real Spark with Delta (Java 17 or 21, or the course container); their output is real.

## 2. Exercises
| File | What |
|---|---|
| [`exercises/pipelines.py`](exercises/pipelines.py) | 7 graded functions: sliding and session windows, running counts, enrichment, dedup, stream-stream join, `foreachBatch` routing |
| [`exercises/streaming.py`](exercises/streaming.py) | windowed counts with a watermark; upsert a stream into Delta |
| [`exercises/sketches.py`](exercises/sketches.py) | reservoir sample, Bloom filter, HyperLogLog |

```bash
make test-module M=07_streaming
```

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
