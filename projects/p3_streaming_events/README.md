# Project 3 · Streaming events: clickstream to real-time metrics

**Level:** intermediate · **After modules:** 07, 09 · **Runs:** locally with Redpanda (`docker compose --profile stream up`), then Azure Event Hubs (Kafka endpoint) and Fabric Eventstream.

## Scenario
A mobile app emits events (`view`, `add_to_cart`, `purchase`) with `event_id`, `user_id`, `session_id`,
`event_time`, `properties`. Product wants conversion funnels per 5 minutes with < 2 minutes of delay,
and a daily unique-user count that must be cheap.

## Build
1. **Producer:** `producer.py` sends JSON events to topic `events` with realistic issues: 2% duplicates,
   5% late events (up to 20 minutes), occasional malformed JSON.
2. **Bronze stream:** Kafka → Delta with raw value, topic, partition, offset, Kafka timestamp. Malformed
   records kept with an error column.
3. **Silver stream:** parse with an explicit schema, `dropDuplicatesWithinWatermark(["event_id"])`,
   watermark 15 minutes.
4. **Gold streams:** 5-minute tumbling funnel counts; session windows per user; `foreachBatch` MERGE into
   a `user_last_seen` table.
5. **Sketches:** daily unique users with your HyperLogLog (module 07) and with `approx_count_distinct`;
   compare error and cost against `count(distinct)`.
6. **Azure:** point the same code at Event Hubs (Kafka endpoint, SASL/OAuth) on Databricks; then build the
   equivalent in Fabric with Eventstream → Eventhouse and KQL (`summarize ... by bin(event_time, 5m)`).
7. **Ops:** a runbook for restarting from a checkpoint, changing the query (new checkpoint + backfill),
   and monitoring lag (`StreamingQueryListener` or query progress metrics).

## Acceptance criteria
- Duplicates never double count; events later than the watermark are counted in a `late_events` metric.
- Restart after killing the stream: totals match a batch recomputation over bronze.
- Documented decision: Structured Streaming vs Eventstream/KQL for this use case, with cost and latency.
