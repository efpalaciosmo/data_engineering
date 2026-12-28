# Lesson 2 · Event time, windows and watermarks

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** aggregate by the time things happened, decide how late data may be, and predict when a window is emitted.

---

## 1. Why this matters

A phone reconnects and sends events from an hour ago. Counting by arrival time gives wrong numbers;
waiting forever uses unbounded memory. A watermark is the explicit trade-off between the two.

## 2. The idea

- **Event time:** when it happened (a column). **Processing time:** when Spark sees it.
- **Window:** a time interval used as a grouping key.
- **Watermark:** `largest event time seen - allowed delay`. It never moves backwards. A window whose
  end is at or before the watermark is closed: its result is final, its state is dropped, and events
  for it that arrive later are discarded.

| Window | Definition | An event belongs to |
|---|---|---|
| tumbling | `window(ts, "10 minutes")` | exactly one |
| sliding (hopping) | `window(ts, "10 minutes", "5 minutes")` | several |
| session | `session_window(ts, "5 minutes")` | the burst it is part of; closes after a gap |

## 3. Step by step

### 3.1 The three window types (on a static DataFrame: same functions)

```python run
from datetime import datetime
from pyspark.sql import functions as F

def at(minute, second=0):
    return datetime(2027, 1, 5, 10, minute, second)

clicks = spark.createDataFrame(
    [("ana", at(1)), ("ana", at(3)), ("ana", at(12)), ("ana", at(14))], "user string, ts timestamp")

def show(window):
    (clicks.groupBy("user", window.alias("w")).count()
     .select("user", F.date_format("w.start", "HH:mm").alias("from"),
             F.date_format("w.end", "HH:mm").alias("to"), "count")
     .orderBy("from").show())

show(F.window("ts", "10 minutes"))
show(F.window("ts", "10 minutes", "5 minutes"))
show(F.session_window("ts", "5 minutes"))
```

<!-- result -->
```text
+----+-----+-----+-----+
|user| from|   to|count|
+----+-----+-----+-----+
| ana|10:00|10:10|    2|
| ana|10:10|10:20|    2|
+----+-----+-----+-----+

+----+-----+-----+-----+
|user| from|   to|count|
+----+-----+-----+-----+
| ana|09:55|10:05|    2|
| ana|10:00|10:10|    2|
| ana|10:05|10:15|    2|
| ana|10:10|10:20|    2|
+----+-----+-----+-----+

+----+-----+-----+-----+
|user| from|   to|count|
+----+-----+-----+-----+
| ana|10:01|10:08|    2|
| ana|10:12|10:19|    2|
+----+-----+-----+-----+
```
<!-- /result -->

Read the session result: a session ends 5 minutes after its **last** event, so its length depends on
the data.

### 3.2 A watermark, batch by batch

Ten minute windows, ten minutes of allowed delay, append mode: a window is written only once, when
it closes.

```python run
import json, os, tempfile

base = tempfile.mkdtemp()
landing, gold, checkpoint = f"{base}/landing", f"{base}/gold", f"{base}/checkpoint"
os.makedirs(landing)
spark.conf.set("spark.sql.shuffle.partitions", "2")

def arrive(name, *times):
    with open(f"{landing}/{name}.json", "w") as f:
        f.write("\n".join(json.dumps({"ts": f"2027-01-05T{t}:00Z"}) for t in times))
    events = spark.readStream.schema("ts timestamp").json(landing)
    query = (events.withWatermark("ts", "10 minutes")
             .groupBy(F.window("ts", "10 minutes")).count()
             .select(F.date_format("window.start", "HH:mm").alias("window"), "count")
             .writeStream.format("delta").option("checkpointLocation", checkpoint)
             .trigger(availableNow=True).start(gold))
    query.awaitTermination()
    print(f"after {name} {list(times)}")
    spark.read.format("delta").load(gold).orderBy("window").show()

arrive("first", "10:01", "10:04", "10:07")
```

<!-- result -->
```text
after first ['10:01', '10:04', '10:07']
+------+-----+
|window|count|
+------+-----+
+------+-----+
```
<!-- /result -->

Nothing is written. The largest time is 10:07, so the watermark is 09:57 and the window
10:00–10:10 is still open.

```python run
arrive("second", "10:12", "10:03")
```

<!-- result -->
```text
after second ['10:12', '10:03']
+------+-----+
|window|count|
+------+-----+
+------+-----+
```
<!-- /result -->

10:03 arrived after 10:07 had been seen, and is still accepted: its window is open. The watermark is
now 10:02.

```python run
arrive("third", "10:31")
```

<!-- result -->
```text
after third ['10:31']
+------+-----+
|window|count|
+------+-----+
| 10:00|    4|
| 10:10|    1|
+------+-----+
```
<!-- /result -->

The watermark jumps to 10:21, closing both earlier windows. The 10:00 window counts four events,
including the late 10:03.

```python run
arrive("fourth", "10:02", "10:45")
```

<!-- result -->
```text
after fourth ['10:02', '10:45']
+------+-----+
|window|count|
+------+-----+
| 10:00|    4|
| 10:10|    1|
+------+-----+
```
<!-- /result -->

10:02 is behind the watermark: it is **dropped**, silently, and the closed window does not change.
10:45 moves the watermark to 10:35, which is before the end of the 10:30 window (10:40), so that
window is still not written.

### 3.3 Choosing the delay

Longer delay: fewer events lost, more state, later results. Measure the lateness of your source
(`ingest_time - event_time`, a high percentile) and pick from data. If nothing may be lost, keep the
raw events in bronze and recompute affected windows with a batch job.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| no watermark on a windowed aggregation | state grows until the job dies | add one |
| `withWatermark` after `groupBy` | it has no effect on the aggregation | put it before, on the same column |
| expecting results immediately in append mode | empty sink for window + delay | that is the semantics; use `update` mode if partial results are wanted |
| testing with one batch | the window never closes | send a later event |

## 5. Recap

- Group by event time, not arrival time.
- `watermark = max event time - delay`; windows ending before it are final, later arrivals dropped.
- The delay trades completeness for memory and latency.

## 6. Check yourself

1. With a 15 minute delay and 5 minute windows, the largest time seen is 12:31. Which windows are closed?
2. Why did the 10:00 window not appear after the second batch?
3. How many 10 minute windows sliding every 2 minutes contain one event?

<details><summary>Answers</summary>

1. The watermark is 12:16, so windows ending at or before 12:15 (12:10–12:15 and earlier). 12:15–12:20 is open.
2. The watermark was 10:02, before the window's end at 10:10.
3. Five (window length divided by slide).
</details>

## 7. Practice

`windowed_counts` in [`exercises/streaming.py`](../exercises/streaming.py); `sliding_revenue` and
`user_sessions` in [`exercises/pipelines.py`](../exercises/pipelines.py).
