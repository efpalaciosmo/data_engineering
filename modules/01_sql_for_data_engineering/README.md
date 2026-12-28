# Module 01 · SQL for data engineering

> **Goal:** write the SQL that data engineering interviews and real pipelines actually need:
> deduplication, windows, gaps-and-islands, sessionization, point-in-time joins and reconciliation.
> You already know `SELECT ... JOIN ... GROUP BY`; this module is about the patterns on top.

**Time:** ~8 h · **Engine:** DuckDB (fast, zero setup). Every pattern here runs unchanged or almost
unchanged on Spark SQL (Databricks), T-SQL (Fabric Warehouse) and KQL has close equivalents (module 11).

## 1. Theory (read, then do the exercises)

### 1.1 Logical query processing order
SQL is declarative, but it is *evaluated* in this logical order:

`FROM/JOIN → WHERE → GROUP BY → HAVING → window functions → SELECT → DISTINCT → ORDER BY → LIMIT`

Consequences you must be able to explain in an interview:
- You cannot use a window function in `WHERE` (it doesn't exist yet). Wrap it in a CTE, or use
  `QUALIFY` (Databricks SQL, DuckDB, Snowflake; *not* T-SQL).
- `WHERE` filters rows before aggregation; `HAVING` filters groups after it.
- A `LEFT JOIN` followed by `WHERE right.col = ...` silently becomes an inner join. Put the
  predicate in the `ON` clause if you want to keep unmatched rows.

### 1.2 NULL is not a value, it is "unknown"
SQL uses three-valued logic (TRUE, FALSE, UNKNOWN). `NULL = NULL` is UNKNOWN, so:
- Comparing columns for change detection needs `IS DISTINCT FROM` (null-safe), or `<=>` in Spark SQL.
- `NOT IN (subquery)` returns nothing if the subquery contains a NULL. Prefer `NOT EXISTS` / anti-join.
- `COUNT(col)` skips NULLs, `COUNT(*)` does not. `AVG` ignores NULLs (it is *not* `SUM/COUNT(*)`).

### 1.3 Join types as set operations
| Join | Keeps | Typical DE use |
|---|---|---|
| inner | matches only | enrich facts with dimensions |
| left | all left rows | keep facts even if the dimension is late ("late-arriving dimension") |
| full outer | everything | reconciliation between source and target |
| semi (`EXISTS`, `LEFT SEMI JOIN` in Spark) | left rows that match, no duplication | filter by membership |
| anti (`NOT EXISTS`, `LEFT ANTI JOIN`) | left rows with no match | "what is missing in target?" |
| cross | Cartesian product | date spines, small config tables |

Join cardinality matters more than syntax: **a join on a non-unique key multiplies rows**. Always know
the grain (one row per what?) of both sides before joining. This is the #1 cause of wrong totals.

### 1.4 Window functions
`f(...) OVER (PARTITION BY p ORDER BY o frame)`
- *Ranking*: `ROW_NUMBER` (unique), `RANK` (gaps on ties), `DENSE_RANK` (no gaps).
- *Offset*: `LAG`, `LEAD`, `FIRST_VALUE`, `LAST_VALUE` (careful with the default frame!).
- *Aggregates over a frame*: running totals, moving averages.

The **frame** is the subtle part:
- `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` → the previous 6 *rows*, whatever their dates.
- `RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW` → rows whose order key is within 6 *days*.
- Default frame with `ORDER BY` is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which is why
  `LAST_VALUE` "doesn't work" for most people.

### 1.5 Patterns you will implement
1. **Latest record per key** (dedup): `ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC, tie_breaker DESC) = 1`.
   Always add a deterministic tie-breaker, otherwise reruns can pick different rows (non-idempotent pipeline).
2. **Running and moving aggregates** with explicit frames.
3. **Gaps and islands.** For consecutive integers (or dates) $d_1 < d_2 < \dots$, the quantity
   $d_i - i$ is constant inside a run of consecutive values and jumps between runs. So
   `date - ROW_NUMBER()` is a group key for "streaks". Dedupe first, or duplicates break the invariant.
4. **Sessionization.** Mark a row as a session start when the gap to the previous event exceeds a
   threshold, then `SUM(is_start) OVER (ORDER BY ts)` is the session id (a cumulative sum of an indicator).
5. **Point-in-time (as-of) join** against an SCD Type 2 dimension: join on key and
   `valid_from <= event_ts < coalesce(valid_to, infinity)` (half-open intervals avoid double matches).
6. **Reconciliation** (data diff) between a source and a target: full outer join + null-safe comparison
   (or a row hash), classified into missing / unexpected / changed.

### 1.6 Dialect notes you will meet at work
| Feature | DuckDB | Spark SQL (Databricks) | T-SQL (Fabric Warehouse) |
|---|---|---|---|
| filter on window | `QUALIFY` | `QUALIFY` | CTE + `WHERE` |
| null-safe equality | `IS NOT DISTINCT FROM` | `<=>` or `IS NOT DISTINCT FROM` | `IS NOT DISTINCT FROM` (recent versions) |
| upsert | `INSERT ... ON CONFLICT` / `MERGE` | `MERGE INTO` (Delta) | `MERGE` |
| date diff | `date_diff('day', a, b)` | `datediff(b, a)` | `DATEDIFF(day, a, b)` |

## 2. Exercises (attempt first, no AI)
Each file in `exercises/` has the task in its header comment and a placeholder query. Replace the
placeholder. Then run:

```bash
pytest modules/01_sql_for_data_engineering -q              # grades your SQL
DE_TARGET=solutions pytest modules/01_sql_for_data_engineering -q   # only after you pass or get stuck for 30+ min
```

| # | File | Pattern | Interview frequency |
|---|---|---|---|
| 1 | `01_latest_record.sql` | dedup with deterministic tie-break | very high |
| 2 | `02_running_and_moving.sql` | running total + 7-day calendar moving average | very high |
| 3 | `03_gaps_and_islands.sql` | login streaks | high |
| 4 | `04_sessionize.sql` | 30-minute sessions | high |
| 5 | `05_point_in_time_join.sql` | as-of join to SCD2 | medium (senior roles: high) |
| 6 | `06_reconcile.sql` | source vs target diff | medium, very common at work |

**Stretch (no tests, write them yourself):** median order value per store without `MEDIAN()`;
top-3 products per category with ties; month-over-month growth with `LAG`; a date spine with
`generate_series` + left join to show days with zero revenue.

## 3. Extra practice
- [DataLemur](https://datalemur.com/) and [LeetCode SQL 50](https://leetcode.com/studyplan/top-sql-50/):
  do 2 problems a day for 3 weeks, timed (15 min each).
- [DuckDB SQL docs: window functions](https://duckdb.org/docs/sql/functions/window_functions).
- [Databricks SQL language reference](https://learn.microsoft.com/azure/databricks/sql/language-manual/).

## 4. Certification mapping
- **DP-750 / Databricks DE Associate:** transform with filtering, grouping, joins, union/intersect/except,
  pivot/unpivot; dedup; load with merge/insert/append.
- **DP-700:** transform data by using SQL; handle duplicate, missing and late-arriving data; T-SQL errors.

## 5. Self-check (answer out loud, 1 minute each)
1. Why can `ROW_NUMBER()` dedup make a pipeline non-idempotent, and how do you fix it?
2. `RANK` vs `DENSE_RANK` vs `ROW_NUMBER` with an example of ties.
3. Why does `NOT IN` with a NULL return no rows?
4. Explain the gaps-and-islands trick mathematically.
