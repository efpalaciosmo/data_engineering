# Lesson 3 · Incremental loads: watermarks, CDC and backfills

**Time:** 2.5 h · **You will be able to:** design an incremental load, say what it misses, and make it safe to rerun and to backfill.

---

## 1. Why this matters

Reloading everything stops working as tables grow. "How do you load only what changed?" is asked in
almost every data engineering interview, whatever the tool.

## 2. The idea

| Technique | How | Catches inserts | updates | deletes |
|---|---|---|---|---|
| full load | copy everything, replace the target | yes | yes | yes |
| **watermark** | rows where `modified_at` > last value | yes | only if the column changes | **no** |
| change tracking / **CDC** | read the database's change log | yes | yes | yes |
| new files | files modified since the last run, or an event trigger | yes | new versions | no |

## 3. Step by step

### 3.1 The watermark pattern

```text
1. old = last watermark from the control table
2. new = max(modified_at) in the source
3. copy rows where modified_at > old and modified_at <= new
4. save new, only if the copy succeeded
```

The upper bound matters: rows inserted while the copy runs are left for the next run instead of being
half loaded. Saving the watermark **after** the copy means a failure repeats the window.

```python run
from de_course.adf import Runner, course_database

runner = Runner(course_database())
print(runner.query("SELECT * FROM ctl_watermark"))
print(runner.query("SELECT max(order_ts) AS new_watermark FROM orders"))
```

<!-- result -->
```text
[{'table_name': 'orders', 'watermark': '1900-01-01T00:00:00'}]
[{'new_watermark': '2024-05-20T11:11:00'}]
```
<!-- /result -->

A repeated window can copy a row twice if the failure happened after the write. Use an upsert on the
key, and the repetition does no harm: **at-least-once delivery plus an idempotent write**.

### 3.2 What a watermark misses

- **Deletes:** the row is gone, so no query returns it. Use CDC, soft deletes, or compare keys.
- **Late commits:** a transaction that started early and committed after your run has an older timestamp
  than the watermark. Read with a safety overlap (for example, subtract 10 minutes) and upsert.
- **Columns that do not change:** `order_ts` never changes when the status does. You need a real
  `modified_at`, maintained by the database.

### 3.3 CDC

SQL Server change tracking and CDC, or log-based tools, give a stream of `insert`, `update`, `delete`
with a sequence. Land the changes in bronze as they come, then apply them to silver with `MERGE`
ordered by the sequence (module 05, lesson 2). In Fabric, **Copy job** and **mirroring** handle this
for supported sources.

### 3.4 Tumbling windows and backfill

A **tumbling window trigger** fires once per fixed interval, passes `windowStart` and `windowEnd` as
parameters, remembers the state of each window and can run windows in the past (**backfill**).

Write each window so that it can run twice:

```text
delete from target where ts >= windowStart and ts < windowEnd     (preCopyScript)
copy the source rows of the same range
```

A **schedule trigger** only says "run now"; it does not track windows or backfill.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `>=` on the old watermark | the last row is loaded again | `>` old and `<=` new |
| updating the watermark before copying | rows lost after a failure | update it last |
| `utcNow()` inside the query | a rerun reads a different window | pass the window as parameters |
| source time zone differs from yours | gaps or overlaps | keep watermarks in UTC |
| assuming deletes arrive | target keeps deleted rows | CDC or reconciliation |

## 5. Recap

- Watermark: bounded window, saved after success, upsert at the target.
- It does not see deletes, and needs a reliable modified column.
- Parameterised windows make reruns and backfills trivial.

## 6. Check yourself

1. Design an incremental load from an operational SQL database.
2. Your counts differ slightly from the source every week. Causes?
3. Schedule trigger or tumbling window for an hourly load that must never skip an hour?

<details><summary>Answers</summary>

1. Watermark on a `modified_at` column (or CDC), control table, bounded window, upsert on the key,
   watermark saved after success, row counts logged and reconciled.
2. Deletes, late commits, time zones, rows updated without touching the modified column.
3. Tumbling window: it tracks every window, retries and backfills.
</details>

## 7. Practice

`exercises/medium/m01_incremental_watermark.json`, `exercises/hard/h02_backfill_window.json`.
