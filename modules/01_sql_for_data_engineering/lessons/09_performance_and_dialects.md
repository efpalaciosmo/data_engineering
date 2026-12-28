# Lesson 9 · Performance basics and SQL dialects (DuckDB, Databricks, Fabric)

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1.5 h · **You will be able to:** explain why a query is slow on a distributed engine, use
the few techniques that fix most cases, and translate a query between DuckDB, Spark SQL (Databricks)
and T-SQL (Fabric Warehouse, Azure SQL).

---

## 1. Why this matters

On your laptop every query is fast. On a lakehouse with billions of rows, the same query can take an
hour and cost real money. Interviewers ask "how would you make this faster?" to see whether you
understand **what the engine has to read and move**, not whether you memorized hints.

## 2. The idea: cost = data read + data moved

A distributed engine (Spark on Databricks, the Fabric engines) does three expensive things:

1. **Read** files from storage (ADLS / OneLake). Reading less is the biggest win.
2. **Shuffle**: move rows between machines so that rows with the same key meet (for `GROUP BY`,
   `JOIN`, `DISTINCT`, window `PARTITION BY`, `ORDER BY`).
3. **Write** files. Too many tiny files makes every later read slow.

Almost every tuning technique reduces one of these.

## 3. Step by step

### 3.1 Read less: columns and rows

Lakehouse tables are Parquet/Delta: **columnar**, with min/max statistics per file.

- **Select only the columns you need.** Columnar storage reads only those columns. `SELECT *` on a
  wide table reads everything.
- **Filter early, on columns the engine can use to skip files.** A filter on a partition column or a
  clustered column lets the engine skip whole files (*partition pruning* / *data skipping*).
- **Keep filters "sargable"**: compare the raw column with a constant.

```sql
-- Can skip files: the engine compares file min/max of order_ts with the constants
WHERE order_ts >= TIMESTAMP '2024-03-01' AND order_ts < TIMESTAMP '2024-04-01'

-- Often cannot: the function hides the column from file statistics
WHERE date_format(order_ts, 'yyyy-MM') = '2024-03'
```

### 3.2 See the plan

Every engine shows how it will run a query. Read it from the bottom (scans) up.

```sql
EXPLAIN SELECT category, count(*) FROM products WHERE is_active GROUP BY category;   -- DuckDB, Spark
EXPLAIN ANALYZE ...                                                                -- DuckDB: with real timings
```

What to look for:

| In the plan | Meaning |
|---|---|
| `PushedFilters` / filter inside the scan | good: filtering while reading |
| `Exchange` (Spark) | a shuffle; count them |
| `BroadcastHashJoin` | small table copied to every machine; no shuffle of the big table |
| `SortMergeJoin` | both sides shuffled and sorted; normal for big-big joins |
| files read vs files total (Databricks query profile) | data skipping worked or didn't |

In Databricks, the **query profile** in the SQL editor (or the Spark UI for notebooks) shows rows and
bytes per step. Look for the step with the most time, then for skew: one task much slower than the
rest because one key has most of the rows.

### 3.3 Joins: broadcast the small side

When one side is small (a dimension, a lookup), the engine can send a copy to every machine instead
of shuffling the big side. Spark does it automatically under a size threshold, and you can hint it:

```sql
SELECT /*+ BROADCAST(p) */ i.order_id, p.category
FROM order_items i JOIN products p ON i.product_id = p.product_id;
```

Adaptive Query Execution (AQE, on by default in Databricks) also switches joins and splits skewed
partitions at runtime. Module 12 shows how to check what it did.

### 3.4 Aggregate before you join

Joining two detailed tables and then aggregating moves far more rows than aggregating first. It's also
the fan-out fix from lesson 3:

```sql run
-- Revenue and payments per order: aggregate each side to the order grain, then join 1:1
WITH items AS (
  SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS revenue
  FROM order_items GROUP BY order_id
),
pays AS (
  SELECT order_id, sum(amount) AS paid FROM payments GROUP BY order_id
)
SELECT o.order_id, i.revenue, coalesce(p.paid, 0) AS paid,
       i.revenue - coalesce(p.paid, 0) AS outstanding
FROM orders o
JOIN items i USING (order_id)
LEFT JOIN pays p USING (order_id)
WHERE o.status = 'completed'
ORDER BY outstanding DESC, o.order_id
LIMIT 5;
```

<!-- result -->
| order_id | revenue | paid | outstanding |
|---|---|---|---|
| 101 | 920.00 | 920.00 | 0.00 |
| 102 | 60.00 | 60.00 | 0.00 |
| 104 | 280.00 | 280.00 | 0.00 |
| 105 | 120.00 | 120.00 | 0.00 |
| 106 | 570.00 | 570.00 | 0.00 |

*5 rows*
<!-- /result -->

### 3.5 Physical layout: partitioning, clustering, file size

| Technique | Use when | Watch out |
|---|---|---|
| **Liquid clustering** (`CLUSTER BY`) | default choice on Databricks for new Delta tables; columns you filter/join on | run `OPTIMIZE` (or enable predictive optimization) |
| **Partitioning** (`PARTITIONED BY`) | very large tables, low-cardinality column (date), most queries filter on it | high cardinality → millions of tiny files |
| **Z-ORDER** | older Delta tables not using liquid clustering | replaced by liquid clustering for new tables |
| **OPTIMIZE** (compaction) | many small files from streaming or frequent MERGE | schedule it; Fabric has V-Order and table maintenance |
| **Statistics** | the optimizer needs row counts to choose joins | `ANALYZE TABLE ... COMPUTE STATISTICS` |

Module 05 (Delta) and module 12 (performance) practice these on real tables.

### 3.6 Dialects: the same query in three engines

You'll write DuckDB in this course, Spark SQL on Databricks and T-SQL in the Fabric Warehouse. The
logic is the same; syntax differs in predictable places.

| Task | DuckDB | Spark SQL / Databricks | T-SQL (Fabric Warehouse, Azure SQL) |
|---|---|---|---|
| first N rows | `LIMIT 10` | `LIMIT 10` | `SELECT TOP 10 ...` |
| safe cast | `try_cast(x AS INT)` | `try_cast(x AS INT)` | `TRY_CAST(x AS INT)` |
| filter a window | `QUALIFY` | `QUALIFY` | CTE + `WHERE` |
| truncate to month | `date_trunc('month', ts)` | `date_trunc('MONTH', ts)` | `DATETRUNC(month, ts)` |
| add days | `d + INTERVAL 3 DAY` | `date_add(d, 3)` | `DATEADD(day, 3, d)` |
| days between | `date_diff('day', a, b)` | `datediff(b, a)` | `DATEDIFF(day, a, b)` |
| string concat | `a \|\| b`, `concat(a, b)` | `concat(a, b)`, `a \|\| b` | `CONCAT(a, b)`, `a + b` |
| join a list into a string | `string_agg(x, ',')` | `array_join(collect_list(x), ',')` | `STRING_AGG(x, ',')` |
| generate days | `generate_series(...)` | `explode(sequence(...))` | `GENERATE_SERIES` + `DATEADD` |
| upsert | `MERGE INTO` / `INSERT ... ON CONFLICT` | `MERGE INTO` (Delta) | `MERGE` (Warehouse) |
| identifiers with spaces | `"my col"` | `` `my col` `` | `[my col]` |
| NULLs in ascending sort | last | first | first |

Fabric note: a **Lakehouse** has a SQL analytics endpoint that is **read-only** T-SQL over its Delta
tables; you write to it with Spark (notebooks) or Dataflows/pipelines. A **Warehouse** supports full
T-SQL writes (`INSERT`, `UPDATE`, `MERGE`, `CREATE TABLE AS SELECT`). DP-700 tests when to use which.

## 4. Common mistakes

| Mistake | Effect | Fix |
|---|---|---|
| `SELECT *` in production queries | reads every column, breaks on schema change | list the columns |
| functions around filter columns | no file skipping | compare the raw column with constants |
| `ORDER BY` in a subquery or a view | a global sort for nothing (ignored or expensive) | sort only the final result |
| `DISTINCT` to hide duplicates from a bad join | expensive shuffle, wrong grain stays hidden | fix the join grain |
| partitioning by a high-cardinality column | millions of tiny files | liquid clustering or a coarser column |
| `count(DISTINCT)` on huge data for a dashboard | big shuffle | `approx_count_distinct` if an estimate is fine |

## 5. Recap

- Cost = what you read + what you shuffle + what you write.
- Read less: needed columns, sargable filters on clustered/partition columns.
- Shuffle less: broadcast small sides, aggregate before joining, avoid needless `DISTINCT`/`ORDER BY`.
- Write well: liquid clustering, `OPTIMIZE`, no tiny files.
- Dialects differ in `TOP`/`LIMIT`, dates, `QUALIFY` and quoting; the logic is the same.

## 6. Check yourself

1. Why can `WHERE year(order_ts) = 2024` be slower than `WHERE order_ts >= '2024-01-01' AND order_ts < '2025-01-01'`?
2. A join of a 2 TB fact with a 5 MB dimension is slow. What do you check first?
3. You need to write data into a Fabric Lakehouse table. Can you use T-SQL `INSERT` through its SQL
   analytics endpoint?

<details><summary>Answers</summary>

1. The engine can compare the constants with each file's min/max `order_ts` and skip files; with a
   function around the column, many engines can't use those statistics and read every file.
2. Whether it's a broadcast join (the plan or query profile). If it's a sort-merge join, the 2 TB
   side is being shuffled; broadcast the dimension, check statistics, and look for skew.
3. No. The SQL analytics endpoint is read-only. Write with Spark, a pipeline or a Dataflow, or use a
   Fabric Warehouse if you need T-SQL writes.
</details>

## 7. Practice

Translate three of your earlier solutions (one window, one date spine, one MERGE) to Spark SQL and run
them in Databricks Free Edition; translate one to T-SQL and run it in the free Azure SQL container or a
Fabric trial Warehouse (see `docs/free-labs.md`). Then do `exercises/hard/h09_cohort_retention.sql`.
