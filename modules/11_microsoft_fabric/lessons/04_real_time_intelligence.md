# Lesson 4 · Real-Time Intelligence and KQL

**Time:** 3 h · **You will be able to:** route a stream with Eventstream, query it in KQL, keep aggregates up to date, and pick the streaming engine.

---

## 1. Why this matters

KQL is one of the three languages of DP-700 and the one you probably have not used. It is small and
you can be productive in an afternoon. The streaming concepts behind it (event time, windows,
late data) are in [module 07](../../07_streaming/).

## 2. The idea

```text
sources ──> Eventstream ──> Eventhouse (KQL database) ──> Real-Time Dashboard, KQL queryset
  Event Hubs, IoT Hub,        │            └─ materialized views, update policies
  Kafka, database CDC,        ├──> Lakehouse (Delta)
  custom endpoint             └──> Activator (alert or action)
```

## 3. Step by step

### 3.1 Eventstream

No-code transformations between source and destination: filter, manage fields, expand, aggregate,
**group by** (windowed), join, union; there is also a SQL operator. Windows:

| Window | Shape | Example question |
|---|---|---|
| tumbling | fixed, no overlap | orders per 5 minutes |
| hopping | fixed, overlapping by a step | orders in the last 10 minutes, every minute |
| sliding | emits when the content changes | more than 3 failures within 60 seconds |
| session | closes after a gap of silence | one user visit |
| snapshot | events with the same timestamp | total at each reading instant |

### 3.2 KQL from SQL

A query is a pipeline: table first, then operators separated by `|`.

```kusto
bikes_raw
| where Timestamp > ago(1h)
| summarize bikes = avg(No_Bikes), events = count() by Neighbourhood, bin(Timestamp, 5m)
| order by Timestamp asc
| render timechart
```

| SQL | KQL |
|---|---|
| `SELECT a, b` | `project a, b` |
| `SELECT *, x*2 AS y` | `extend y = x * 2` |
| `WHERE` | `where` |
| `GROUP BY` | `summarize ... by ...` |
| `ORDER BY ... LIMIT 10` | `top 10 by col desc` |
| `COUNT(DISTINCT x)` | `dcount(x)` (approximate) |
| `ROW_NUMBER() ... = 1` per key | `summarize arg_max(Timestamp, *) by key` |
| `JOIN` | `join kind=inner (...) on key` |
| CTE | `let name = ...;` |

Two traps: put the **small** table on the **left** of a `join`, and the default join kind is
`innerunique`, which drops duplicate keys on the left. Write the kind.

`where` early, on time first: data is stored in time-ordered extents, so a time filter skips most of them.
Use `has` (whole terms, indexed) rather than `contains` (substring scan) when you can.

### 3.3 Semi-structured and time series

```kusto
events
| extend payload = parse_json(body)
| extend user = tostring(payload.user.id), items = payload.items
| mv-expand item = items
| project Timestamp, user, sku = tostring(item.sku), qty = toint(item.qty)
```

```kusto
bikes_raw
| make-series events = count() default = 0 on Timestamp from ago(1d) to now() step 5m by Neighbourhood
| extend (anomaly, score, baseline) = series_decompose_anomalies(events)
```

`make-series` fills the empty bins that `summarize` would skip.

### 3.4 Keeping results ready

**Materialized view:** an aggregation maintained as data arrives, such as the latest state per key.

```kusto
.create materialized-view bikes_latest on table bikes_raw {
    bikes_raw | summarize arg_max(Timestamp, *) by BikepointID
}
```

**Update policy:** a function that runs on every ingestion into a source table and writes to a
target table. It is how you build bronze to silver inside an Eventhouse.

```kusto
.create-or-alter function parse_bikes() {
    bikes_raw
    | extend occupancy = todouble(No_Bikes) / (No_Bikes + No_Empty_Docks)
    | project Timestamp, BikepointID, occupancy
}

.alter table bikes_silver policy update
@'[{"IsEnabled": true, "Source": "bikes_raw", "Query": "parse_bikes()", "IsTransactional": true}]'
```

**Retention and cache:** `softdelete` says how long data exists; the **hot cache** says how much of
it is kept on fast storage.

```kusto
.alter table bikes_raw policy retention softdelete = 365d
.alter table bikes_raw policy caching hot = 30d
```

### 3.5 Shortcuts in an Eventhouse

A KQL database can query Delta in OneLake through a shortcut without ingesting it
(`external_table("name")`). It is slower than native tables; **query acceleration** caches a chosen
period of the shortcut to close most of the gap. Choose native ingestion for the hottest, highest
volume data. In the other direction, **OneLake availability** publishes a KQL table as Delta so that
Spark and Power BI can read it.

### 3.6 Which streaming engine

| | Eventstream | Spark Structured Streaming | Eventhouse (KQL) |
|---|---|---|---|
| you write | no code or light SQL | Python | KQL |
| good at | capturing and routing | complex logic, `MERGE`, libraries | fast queries over huge event tables |
| latency | seconds | seconds to minutes | seconds |
| state across events | simple windows | full control, watermarks | views and time series functions |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| no time filter | scans the whole table | filter on time first |
| default `join` | left duplicates vanish | state `kind=` |
| recomputing the latest state on every dashboard refresh | slow, costly | materialized view |
| short retention on the only copy | data is gone | also land it in a lakehouse |
| windowing on arrival time | late events land in the wrong window | use event time |

## 5. Recap

- Eventstream routes, Eventhouse stores and queries, Activator reacts.
- `summarize ... by bin()`, `arg_max`, `make-series` cover most questions.
- Materialized views for aggregates, update policies for transformations on ingestion.

## 6. Check yourself

1. Latest reading of each sensor from a billion rows, on a dashboard refreshed every 30 seconds.
2. An update policy must not leave the raw table ahead of the silver table. Which setting?
3. Count failures per 10 minutes including the minutes with none.

<details><summary>Answers</summary>

1. A materialized view with `arg_max(ts, *) by sensor_id`.
2. `"IsTransactional": true`: if the transformation fails, the source ingestion fails too.
3. `make-series count() default = 0 on ts ... step 10m`.
</details>

## 7. Practice

[Lab 04](../labs/lab04_real_time_intelligence.md) and the ten [KQL exercises](../exercises/kql_exercises.kql).
Microsoft Learn: [KQL quick reference](https://learn.microsoft.com/kusto/query/kql-quick-reference),
and `explain SELECT ...` in a queryset shows the KQL for a SQL query.
