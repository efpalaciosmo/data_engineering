# Lesson 8 · Data engineering patterns in SQL

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 2.5 h · **You will be able to:** solve the problems that show up in real pipelines and in
interviews: streaks (gaps and islands), sessions, slowly changing dimensions, point-in-time joins,
upserts with MERGE, incremental loads and reconciliation.

Every pattern here is built from lessons 4 to 7. If one feels hard, go back to window functions.

---

```sql setup
CREATE TABLE logins AS SELECT * FROM (VALUES
  (1, DATE '2024-01-01'), (1, DATE '2024-01-02'), (1, DATE '2024-01-02'), (1, DATE '2024-01-03'),
  (1, DATE '2024-01-05'), (1, DATE '2024-01-06'), (1, DATE '2024-01-10'),
  (2, DATE '2024-01-01'), (2, DATE '2024-01-03')
) AS t(user_id, login_date);
```

## 1. Gaps and islands: find streaks

**Question:** for each user, find each run of consecutive login days.

**Trick:** for consecutive dates, `date - row_number()` is constant. Each constant value is one
island. Let's see it in steps.

```sql run
WITH days AS (SELECT DISTINCT user_id, login_date FROM logins)   -- duplicates would break the trick
SELECT user_id, login_date,
       row_number() OVER (PARTITION BY user_id ORDER BY login_date)                AS rn,
       login_date - CAST(row_number() OVER (PARTITION BY user_id ORDER BY login_date) AS INT) AS island
FROM days
WHERE user_id = 1
ORDER BY login_date;
```

<!-- result -->
| user_id | login_date | rn | island |
|---|---|---|---|
| 1 | 2024-01-01 | 1 | 2023-12-31 |
| 1 | 2024-01-02 | 2 | 2023-12-31 |
| 1 | 2024-01-03 | 3 | 2023-12-31 |
| 1 | 2024-01-05 | 4 | 2024-01-01 |
| 1 | 2024-01-06 | 5 | 2024-01-01 |
| 1 | 2024-01-10 | 6 | 2024-01-04 |

*6 rows*
<!-- /result -->

Jan 1, 2 and 3 all map to Dec 31; Jan 5 and 6 to Jan 1; Jan 10 to Jan 4. The island value itself
means nothing; it only has to be the same inside a streak and different between streaks. Now group by the island:

```sql run
WITH days AS (SELECT DISTINCT user_id, login_date FROM logins),
islands AS (
  SELECT user_id, login_date,
         login_date - CAST(row_number() OVER (PARTITION BY user_id ORDER BY login_date) AS INT) AS island
  FROM days
)
SELECT user_id, min(login_date) AS streak_start, max(login_date) AS streak_end, count(*) AS days
FROM islands
GROUP BY user_id, island
ORDER BY user_id, streak_start;
```

<!-- result -->
| user_id | streak_start | streak_end | days |
|---|---|---|---|
| 1 | 2024-01-01 | 2024-01-03 | 3 |
| 1 | 2024-01-05 | 2024-01-06 | 2 |
| 1 | 2024-01-10 | 2024-01-10 | 1 |
| 2 | 2024-01-01 | 2024-01-01 | 1 |
| 2 | 2024-01-03 | 2024-01-03 | 1 |

*5 rows*
<!-- /result -->

Where you'll see it: uptime windows, consecutive failed loads, subscription periods, "longest
streak" interview questions.

## 2. Sessionization

**Question:** split each user's clickstream into sessions; a new session starts after 30 minutes of
inactivity.

**Trick:** flag each event that starts a session (first event, or gap > 30 min), then a running sum
of the flags numbers the sessions. "Flag then running sum" solves many problems.

```sql run
WITH flagged AS (
  SELECT user_id, event_ts, event_type,
         CASE WHEN lag(event_ts) OVER w IS NULL
                OR event_ts - lag(event_ts) OVER w > INTERVAL 30 MINUTE
              THEN 1 ELSE 0 END AS is_new_session
  FROM web_events
  WINDOW w AS (PARTITION BY user_id ORDER BY event_ts)
)
SELECT user_id, event_ts, event_type, is_new_session,
       sum(is_new_session) OVER (PARTITION BY user_id ORDER BY event_ts
                                 ROWS UNBOUNDED PRECEDING) AS session_no
FROM flagged
WHERE user_id IN (1, 4)
ORDER BY user_id, event_ts;
```

<!-- result -->
| user_id | event_ts | event_type | is_new_session | session_no |
|---|---|---|---|---|
| 1 | 2024-03-07 20:50:00 | view | 1 | 1 |
| 1 | 2024-03-07 21:05:00 | add_to_cart | 0 | 1 |
| 1 | 2024-03-07 21:28:00 | checkout | 0 | 1 |
| 1 | 2024-03-08 09:00:00 | view | 1 | 2 |
| 4 | 2024-03-02 08:10:00 | view | 1 | 1 |
| 4 | 2024-03-02 08:40:00 | add_to_cart | 0 | 1 |
| 4 | 2024-03-02 08:44:00 | checkout | 0 | 1 |

*7 rows*
<!-- /result -->

Aggregate by `(user_id, session_no)` to get session start, end, length and whether it reached
`checkout` (a funnel).

## 3. Slowly changing dimensions type 2 (SCD2)

A **type 1** dimension overwrites: you only know the customer's current city. A **type 2**
dimension keeps history: one row per version, with `valid_from` and `valid_to`.

We get monthly snapshots of each customer's city. Build SCD2 rows: a new version only when the city
changes. This is gaps and islands again, on values instead of dates.

```sql run
WITH changes AS (
  SELECT customer_id, snapshot_date, city,
         CASE WHEN city IS DISTINCT FROM lag(city) OVER w THEN 1 ELSE 0 END AS changed
  FROM customer_snapshots
  WINDOW w AS (PARTITION BY customer_id ORDER BY snapshot_date)
),
versions AS (
  SELECT *, sum(changed) OVER (PARTITION BY customer_id ORDER BY snapshot_date
                               ROWS UNBOUNDED PRECEDING) AS version
  FROM changes
),
collapsed AS (
  SELECT customer_id, version, city, min(snapshot_date) AS valid_from
  FROM versions
  GROUP BY customer_id, version, city
)
SELECT customer_id, version, city, valid_from,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) AS valid_to,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) IS NULL AS is_current
FROM collapsed
ORDER BY customer_id, valid_from;
```

<!-- result -->
| customer_id | version | city | valid_from | valid_to | is_current |
|---|---|---|---|---|---|
| 1 | 1 | Bogota | 2024-01-01 | 2024-03-01 | False |
| 1 | 2 | Medellin | 2024-03-01 | 2024-05-01 | False |
| 1 | 3 | Bogota | 2024-05-01 | NULL | True |
| 2 | 1 | Medellin | 2024-01-01 | 2024-02-01 | False |
| 2 | 2 | Cartagena | 2024-02-01 | 2024-04-01 | False |
| 2 | 3 | Medellin | 2024-04-01 | NULL | True |

*6 rows*
<!-- /result -->

Notice customer 1 moves Bogota → Medellin → **Bogota**: three versions, not two. Grouping by city
alone would wrongly merge the first and last version. That is why we number versions first.

Conventions to agree on with your team: `valid_to` is **exclusive** (the next version's start), the
current row has `valid_to` NULL (or `9999-12-31`), and there's an `is_current` flag for easy filtering.
In Databricks, Lakeflow's `create_auto_cdc_flow(..., stored_as_scd_type=2)` builds this for you from a
CDC feed; knowing the SQL is still what interviews test.

## 4. Point-in-time (as-of) join

**Question:** for each order, which city did the customer live in **when they ordered**? Joining to
the current city rewrites history.

```sql setup
CREATE TABLE dim_customer_scd2 AS SELECT * FROM (VALUES
  (1, 'Bogota',   DATE '2024-01-01', DATE '2024-03-01'),
  (1, 'Medellin', DATE '2024-03-01', DATE '2024-05-01'),
  (1, 'Bogota',   DATE '2024-05-01', NULL),
  (2, 'Medellin', DATE '2024-01-01', DATE '2024-02-01'),
  (2, 'Cartagena',DATE '2024-02-01', DATE '2024-04-01'),
  (2, 'Medellin', DATE '2024-04-01', NULL)
) AS t(customer_id, city, valid_from, valid_to);
```

```sql run
SELECT o.order_id, o.customer_id, o.order_ts::DATE AS day, d.city AS city_at_order_time
FROM orders o
LEFT JOIN dim_customer_scd2 d
  ON  d.customer_id = o.customer_id
  AND o.order_ts >= d.valid_from
  AND (o.order_ts < d.valid_to OR d.valid_to IS NULL)     -- half-open: [valid_from, valid_to)
WHERE o.customer_id IN (1, 2)
ORDER BY o.order_id;
```

<!-- result -->
| order_id | customer_id | day | city_at_order_time |
|---|---|---|---|
| 101 | 1 | 2024-01-10 | Bogota |
| 102 | 1 | 2024-01-25 | Bogota |
| 103 | 2 | 2024-01-28 | Medellin |
| 104 | 2 | 2024-02-03 | Cartagena |
| 109 | 1 | 2024-03-07 | Medellin |
| 114 | 2 | 2024-04-18 | Medellin |
| 116 | 1 | 2024-05-03 | Bogota |

*7 rows*
<!-- /result -->

The half-open interval guarantees each timestamp matches **exactly one** version, even on the day of
a change. `BETWEEN` would match two versions on that boundary and duplicate the order (fan-out
again). The `LEFT JOIN` keeps orders that have no matching version, so you can detect them.

DuckDB also has an `ASOF JOIN` for "latest row at or before this time"; the range join above works
on every engine, including Spark SQL and T-SQL.

## 5. Upserts with MERGE

Silver and gold tables are usually updated, not rebuilt: insert new keys, update changed ones,
sometimes delete. `MERGE` does that in one atomic statement. This is the core of Delta Lake loads.

```sql run
CREATE TABLE dim_product AS
SELECT product_id, name, unit_price FROM products WHERE product_id <= 3;

CREATE TABLE product_updates AS SELECT * FROM (VALUES
  (2, 'Headphones', 75.00),     -- changed price
  (3, 'USB-C Cable', 10.00),    -- no change
  (9, 'Webcam HD', 60.00)       -- new product
) AS t(product_id, name, unit_price);

MERGE INTO dim_product AS t
USING product_updates AS s
  ON t.product_id = s.product_id
WHEN MATCHED AND t.unit_price <> s.unit_price THEN
  UPDATE SET unit_price = s.unit_price
WHEN NOT MATCHED THEN
  INSERT (product_id, name, unit_price) VALUES (s.product_id, s.name, s.unit_price);

SELECT * FROM dim_product ORDER BY product_id;
```

<!-- result -->
| product_id | name | unit_price |
|---|---|---|
| 1 | Laptop 14 | 900.00 |
| 2 | Headphones | 75.00 |
| 3 | USB-C Cable | 10.00 |
| 9 | Webcam HD | 60.00 |

*4 rows*
<!-- /result -->

Three rules that prevent most MERGE incidents:

1. **The source must have one row per key.** If `product_updates` had two rows for product 2, Delta
   raises "multiple source rows matched"; some engines silently pick one. Deduplicate the source
   first (lesson 5).
2. **Only update when something changed** (`AND t.col <> s.col`, or a row hash). It avoids rewriting
   files and keeps `updated_at` honest. Remember NULLs: use `IS DISTINCT FROM` if columns can be NULL.
3. **MERGE is idempotent if the source is**: running the same batch twice must give the same table.
   That's what lets you retry a failed job safely.

## 6. Incremental loads with a watermark

Reprocessing all history every night doesn't scale. Instead, remember the highest timestamp you
loaded (the **high-water mark**) and only read newer rows next time.

```sql run
CREATE TABLE load_state AS SELECT TIMESTAMP '2024-04-30 23:59:59' AS last_loaded_ts;

SELECT order_id, order_ts
FROM orders
WHERE order_ts > (SELECT last_loaded_ts FROM load_state)
ORDER BY order_ts;
```

<!-- result -->
| order_id | order_ts |
|---|---|
| 116 | 2024-05-03 09:00:00 |
| 117 | 2024-05-04 15:35:00 |
| 118 | 2024-05-20 11:11:00 |

*3 rows*
<!-- /result -->

After a successful load, set `last_loaded_ts` to the max you processed, in the same transaction or
right after the MERGE commits. Traps:

- **Late-arriving rows**: a row with an old `order_ts` that lands after you moved the mark is skipped
  forever. Use an ingestion timestamp (when the row arrived) or reprocess a lookback window
  (`> mark - INTERVAL 2 DAY`) with an idempotent MERGE.
- **Updates**: a watermark on `created_at` misses updated rows. Use `updated_at`, or better, Change
  Data Feed in Delta (module 05), which tells you exactly which rows changed.
- `>=` vs `>`: with `>=` you reload the boundary rows; fine with MERGE, a duplicate with plain INSERT.

Databricks Auto Loader and streaming tables manage this state for you (checkpoints). You still need
to understand it to debug them.

## 7. Reconciliation: prove the load is right

After a load, compare source and target. Counts are not enough: two errors can cancel out. Compare
keys and values:

```sql run
CREATE TABLE src AS SELECT * FROM (VALUES (1,'a',10.0),(2,'b',20.0),(3,'c',30.0),(4,'d',NULL)) t(id,name,amount);
CREATE TABLE tgt AS SELECT * FROM (VALUES (1,'a',10.0),(2,'b',25.0),(4,'d',NULL),(5,'e',50.0)) t(id,name,amount);

SELECT coalesce(s.id, t.id) AS id,
       CASE
         WHEN t.id IS NULL THEN 'missing_in_target'
         WHEN s.id IS NULL THEN 'unexpected_in_target'
         WHEN (s.name, s.amount) IS DISTINCT FROM (t.name, t.amount) THEN 'changed'
         ELSE 'ok'
       END AS status
FROM src s
FULL OUTER JOIN tgt t ON s.id = t.id
ORDER BY id;
```

<!-- result -->
| id | status |
|---|---|
| 1 | ok |
| 2 | changed |
| 3 | missing_in_target |
| 4 | ok |
| 5 | unexpected_in_target |

*5 rows*
<!-- /result -->

Why `IS DISTINCT FROM`: `s.amount <> t.amount` is NULL whenever either side is NULL, so a change from
10 to NULL would be reported as `ok`. `IS DISTINCT FROM` treats two NULLs as equal and NULL vs a
value as different, which is what a data comparison needs.

For big tables, compare aggregates first (count, sum of amounts, count distinct keys, per day), and
only drill into rows for the days that differ.

## 8. Common mistakes

| Pattern | Mistake | Fix |
|---|---|---|
| gaps and islands | duplicate dates break the `date - row_number` trick | `DISTINCT` first |
| sessionize | using `RANGE` frames or forgetting the first event | flag `lag IS NULL` as a new session |
| SCD2 | grouping by value alone merges A→B→A | number versions with a running sum of change flags |
| PIT join | `BETWEEN valid_from AND valid_to` | half-open interval |
| MERGE | duplicate keys in the source | dedupe the source first |
| incremental | watermark on `created_at` only | `updated_at`/ingestion time, lookback window, CDF |
| reconcile | `=`/`<>` with NULLs | `IS DISTINCT FROM` |

## 9. Recap

- Streaks: `date - row_number()` is constant within a streak.
- Sessions and SCD2 versions: flag the change, then a running sum numbers the groups.
- PIT join: `ts >= valid_from AND (ts < valid_to OR valid_to IS NULL)`.
- MERGE: deduplicated source, update only on change, idempotent.
- Incremental: a high-water mark plus a plan for late and updated rows.

## 10. Check yourself

1. Why does `login_date - row_number()` give the same value for consecutive days?
2. In the SCD2 example, what would go wrong if you grouped by `(customer_id, city)` only?
3. A MERGE job ran twice by mistake. With which source design is the table still correct?

<details><summary>Answers</summary>

1. Both increase by exactly 1 per row inside a streak, so their difference stays constant; a gap
   makes the date jump by more than the row number, so the difference changes.
2. Customer 1's two Bogota periods (Jan–Feb and May) would become one version spanning Jan–May,
   hiding the Medellin period in between.
3. When the source has one row per key and the MERGE sets values (not increments them): running it
   again produces the same final state.
</details>

## 11. Practice

`exercises/hard/h03_gaps_and_islands.sql`, `h04_sessionize.sql`, `h05_point_in_time_join.sql`,
`h06_reconcile.sql`, `h07_scd2_from_snapshots.sql`, `h08_session_funnel.sql`.
