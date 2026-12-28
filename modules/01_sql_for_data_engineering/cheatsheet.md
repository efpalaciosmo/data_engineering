# SQL cheat sheet for data engineering

One page to review before an interview or a ticket. Every item is explained in a lesson (L1–L9).

## Evaluation order (L1)

`FROM/JOIN → WHERE → GROUP BY → HAVING → window functions → SELECT → DISTINCT → ORDER BY → LIMIT`

## NULL (L1)

| Expression | Result |
|---|---|
| `NULL = NULL`, `NULL <> 1` | NULL (unknown), so `WHERE` drops the row |
| `x IS NULL` / `x IS DISTINCT FROM y` | TRUE/FALSE, null-safe (Spark also `<=>`) |
| `coalesce(a, b, 'default')` | first non-NULL |
| `count(*)` vs `count(col)` | all rows vs non-NULL values |
| `avg(col)` | ignores NULLs |
| `x NOT IN (subquery with a NULL)` | no rows, use `NOT EXISTS` |

## Grain and joins (L3)

- Before joining, say the grain of each side: "one row per ___".
- Joining two child tables of the same parent multiplies rows: **aggregate first, then join**.
- `LEFT JOIN` + `WHERE right.col = x` = inner join. Put the condition in `ON`.
- Anti join: `WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.k = a.k)`.

## Aggregation (L2)

```sql
count(*) FILTER (WHERE status = 'completed')        -- or sum(CASE WHEN ... THEN 1 ELSE 0 END)
GROUP BY ... HAVING count(*) >= 2                   -- filter groups, not rows
```

## Windows (L5, L6)

```sql
row_number() OVER (PARTITION BY k ORDER BY ts DESC, unique_id DESC)   -- latest per key
rank() / dense_rank()                                                 -- ties: 1,1,3 / 1,1,2
sum(x) OVER (PARTITION BY k ORDER BY d ROWS UNBOUNDED PRECEDING)      -- running total
avg(x) OVER (ORDER BY d RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW)  -- 7 calendar days
lag(x) OVER (PARTITION BY k ORDER BY d)                               -- previous row
x / sum(x) OVER ()                                                    -- share of total
QUALIFY row_number() OVER (...) = 1                                   -- filter (not in T-SQL: use a CTE)
```

Default frame with `ORDER BY` = `RANGE UNBOUNDED PRECEDING`: ties are summed together and
`last_value` returns the current row. Write the frame.

## Cleaning (L7)

```sql
try_cast(replace(trim(txt), ',', '') AS DECIMAL(10,2))   -- NULL instead of failing
lower(trim(email))                                         -- before joining on it
order_ts >= DATE '2024-03-01' AND order_ts < DATE '2024-04-01'   -- half-open, not BETWEEN
generate_series(d1, d2, INTERVAL 1 DAY)  -- Spark: explode(sequence(d1, d2, INTERVAL 1 DAY))
```

Bad rows go to quarantine with a reason; they don't disappear.

## Patterns (L8)

| Problem | Trick |
|---|---|
| streaks (gaps and islands) | `DISTINCT` dates, group by `date - row_number()` |
| sessions | flag `lag IS NULL OR gap > 30 min`, running `sum(flag)` = session number |
| SCD2 from snapshots | flag value changes, running sum = version, `lead(valid_from)` = `valid_to` |
| point-in-time join | `ts >= valid_from AND (ts < valid_to OR valid_to IS NULL)` |
| upsert | `MERGE` with a source deduplicated to one row per key, update only on change |
| incremental load | high-water mark + lookback for late rows; `updated_at` or Change Data Feed |
| reconcile | `FULL OUTER JOIN` + `IS DISTINCT FROM`; `EXCEPT` both ways |
| median without `median()` | `row_number` + `count` per group, average rows `(n+1)/2` and `(n+2)/2` |

## Performance (L9)

Read less (columns, sargable filters on clustered columns) · shuffle less (broadcast small tables,
aggregate before joining, no needless `DISTINCT`/`ORDER BY`) · write well (liquid clustering,
`OPTIMIZE`, no tiny files) · check `EXPLAIN` and the query profile.

## Dialects (L9)

| | DuckDB | Databricks SQL | T-SQL (Fabric Warehouse) |
|---|---|---|---|
| first rows | `LIMIT n` | `LIMIT n` | `TOP n` |
| window filter | `QUALIFY` | `QUALIFY` | CTE + `WHERE` |
| month start | `date_trunc('month', ts)` | `date_trunc('MONTH', ts)` | `DATETRUNC(month, ts)` |
| days between | `date_diff('day', a, b)` | `datediff(b, a)` | `DATEDIFF(day, a, b)` |
| NULLs in ascending sort | last | first | first |
