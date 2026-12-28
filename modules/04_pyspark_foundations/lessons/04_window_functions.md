# Lesson 4 · Window functions in PySpark

<!-- spark -->

**Time:** 1.5 h · **You will be able to:** rank and deduplicate rows, compare a row with the previous
one, and compute running and moving totals, with `Window` specs you can explain.

---

## 1. Why this matters

"Keep the latest version of each record", "top N per group", "change since last month" and "running
total" are the everyday shapes of data engineering, and the most common PySpark interview questions.
All of them are window functions. Module 01 lessons 5 and 6 taught the SQL; the semantics are the
same here, only the syntax changes.

## 2. The idea: a window is OVER (...) as an object

```text
SQL:     row_number() OVER (PARTITION BY customer_id ORDER BY order_ts DESC)
PySpark: F.row_number().over(Window.partitionBy("customer_id").orderBy(F.desc("order_ts")))
```

A window function computes a value for **every row** from a group of related rows, without
collapsing them like `groupBy` does. `partitionBy` says which rows are related, `orderBy` sorts them,
and a **frame** (`rowsBetween` / `rangeBetween`) says which of them count for this row.

Cost: `partitionBy` shuffles by those columns (a wide transformation). A window **without**
`partitionBy` moves all data to one partition, so Spark warns you; on big data that is a bug, on a
small monthly summary it is fine.

## 3. Step by step

```python run
from pyspark.sql import Window
from pyspark.sql import functions as F
from de_course.datasets import retail

t = retail(spark)
orders, items, snapshots = t["orders"], t["order_items"], t["customer_snapshots"]
line_total = F.col("quantity") * F.col("unit_price") * (F.lit(1) - F.col("discount"))
per_order = (orders.where(F.col("status") == "completed").join(items, "order_id")
             .groupBy("customer_id", "order_id", "order_ts")
             .agg(F.round(F.sum(line_total).cast("double"), 2).alias("total")))
```

### 3.1 row_number, rank, dense_rank

```python run
w = Window.partitionBy("customer_id").orderBy(F.desc("total"))
(per_order
 .withColumn("row_number", F.row_number().over(w))
 .withColumn("rank", F.rank().over(w))
 .withColumn("dense_rank", F.dense_rank().over(w))
 .where(F.col("customer_id").isin(1, 7))
 .orderBy("customer_id", "row_number")
 .show())
```

<!-- result -->
```text
+-----------+--------+-------------------+-----+----------+----+----------+
|customer_id|order_id|           order_ts|total|row_number|rank|dense_rank|
+-----------+--------+-------------------+-----+----------+----+----------+
|          1|     101|2024-01-10 09:15:00|920.0|         1|   1|         1|
|          1|     116|2024-05-03 09:00:00|230.0|         2|   2|         2|
|          1|     109|2024-03-07 21:30:00| 90.0|         3|   3|         3|
|          1|     102|2024-01-25 18:40:00| 60.0|         4|   4|         4|
|          7|     118|2024-05-20 11:11:00|330.0|         1|   1|         1|
|          7|     111|2024-03-20 12:00:00| 40.0|         2|   2|         2|
+-----------+--------+-------------------+-----+----------+----+----------+
```
<!-- /result -->

They differ only on ties, and these totals have none. A tiny example with a tie:

```python run
scores = spark.createDataFrame([("a", 90), ("b", 80), ("c", 80), ("d", 70)], "player string, score int")
w_all = Window.orderBy(F.desc("score"))
w_unique = Window.orderBy(F.desc("score"), "player")   # tie-breaker, so b always comes before c
scores.select("player", "score",
              F.row_number().over(w_unique).alias("row_number"),
              F.rank().over(w_all).alias("rank"),
              F.dense_rank().over(w_all).alias("dense_rank")).show()
```

<!-- result -->
```text
+------+-----+----------+----+----------+
|player|score|row_number|rank|dense_rank|
+------+-----+----------+----+----------+
|     a|   90|         1|   1|         1|
|     b|   80|         2|   2|         2|
|     c|   80|         3|   2|         2|
|     d|   70|         4|   4|         3|
+------+-----+----------+----+----------+
```
<!-- /result -->

`row_number` always counts 1, 2, 3, 4, and needs the tie-breaker to decide between b and c; `rank` gives the tied rows
the same number and skips the next one; `dense_rank` doesn't skip. For "exactly one row per group" use `row_number` and make the order **deterministic** by
adding a tie-breaker column (`orderBy(F.desc("total"), "order_id")`), or the chosen row can change
between runs.

### 3.2 Deduplicate: keep the latest version

The most common window in pipelines. `customer_snapshots` has one row per customer per snapshot
date; keep only the latest:

```python run
latest = Window.partitionBy("customer_id").orderBy(F.desc("snapshot_date"))
(snapshots.withColumn("rn", F.row_number().over(latest))
 .where("rn = 1").drop("rn")
 .orderBy("customer_id").show())
```

<!-- result -->
```text
+-------------+-----------+--------+
|snapshot_date|customer_id|    city|
+-------------+-----------+--------+
|   2024-05-01|          1|  Bogota|
|   2024-05-01|          2|Medellin|
+-------------+-----------+--------+
```
<!-- /result -->

`dropDuplicates(["customer_id"])` looks shorter but keeps an **arbitrary** row per key. Use it only
for exact duplicates; use `row_number` when "which row" matters.

### 3.3 Top N per group

```python run
top2 = Window.partitionBy("customer_id").orderBy(F.desc("total"), "order_id")
(per_order.withColumn("rn", F.row_number().over(top2))
 .where("rn <= 2")
 .where(F.col("customer_id") <= 2)
 .orderBy("customer_id", "rn").show())
```

<!-- result -->
```text
+-----------+--------+-------------------+-----+---+
|customer_id|order_id|           order_ts|total| rn|
+-----------+--------+-------------------+-----+---+
|          1|     101|2024-01-10 09:15:00|920.0|  1|
|          1|     116|2024-05-03 09:00:00|230.0|  2|
|          2|     114|2024-04-18 19:45:00|810.0|  1|
|          2|     104|2024-02-03 14:20:00|280.0|  2|
+-----------+--------+-------------------+-----+---+
```
<!-- /result -->

On Databricks SQL you can write the same with `QUALIFY row_number() OVER (...) <= 2`; in PySpark you
add the column and filter it.

### 3.4 lag and lead: compare with the previous row

```python run
by_time = Window.partitionBy("customer_id").orderBy("order_ts")
(per_order
 .withColumn("prev_ts", F.lag("order_ts").over(by_time))
 .withColumn("days_since_prev", F.datediff(F.to_date("order_ts"), F.to_date("prev_ts")))
 .withColumn("next_total", F.lead("total").over(by_time))
 .where(F.col("customer_id").isin(1, 4))
 .orderBy("customer_id", "order_ts")
 .show())
```

<!-- result -->
```text
+-----------+--------+-------------------+-----+-------------------+---------------+----------+
|customer_id|order_id|           order_ts|total|            prev_ts|days_since_prev|next_total|
+-----------+--------+-------------------+-----+-------------------+---------------+----------+
|          1|     101|2024-01-10 09:15:00|920.0|               NULL|           NULL|      60.0|
|          1|     102|2024-01-25 18:40:00| 60.0|2024-01-10 09:15:00|             15|      90.0|
|          1|     109|2024-03-07 21:30:00| 90.0|2024-01-25 18:40:00|             42|     230.0|
|          1|     116|2024-05-03 09:00:00|230.0|2024-03-07 21:30:00|             57|      NULL|
|          4|     106|2024-02-20 10:30:00|570.0|               NULL|           NULL|     160.0|
|          4|     112|2024-04-02 17:25:00|160.0|2024-02-20 10:30:00|             42|      NULL|
+-----------+--------+-------------------+-----+-------------------+---------------+----------+
```
<!-- /result -->

The first row of each partition has no previous row, so `lag` returns NULL (you can pass a default:
`F.lag("x", 1, 0)`).

### 3.5 Running totals: frames

```python run
running = (Window.partitionBy("customer_id").orderBy("order_ts")
           .rowsBetween(Window.unboundedPreceding, Window.currentRow))
(per_order
 .withColumn("running_total", F.round(F.sum("total").over(running), 2))
 .withColumn("order_number", F.row_number().over(by_time))
 .where(F.col("customer_id") == 1)
 .orderBy("order_ts").show())
```

<!-- result -->
```text
+-----------+--------+-------------------+-----+-------------+------------+
|customer_id|order_id|           order_ts|total|running_total|order_number|
+-----------+--------+-------------------+-----+-------------+------------+
|          1|     101|2024-01-10 09:15:00|920.0|        920.0|           1|
|          1|     102|2024-01-25 18:40:00| 60.0|        980.0|           2|
|          1|     109|2024-03-07 21:30:00| 90.0|       1070.0|           3|
|          1|     116|2024-05-03 09:00:00|230.0|       1300.0|           4|
+-----------+--------+-------------------+-----+-------------+------------+
```
<!-- /result -->

The frame says which rows feed the aggregate for the current row:

| Frame | Meaning |
|---|---|
| `rowsBetween(Window.unboundedPreceding, Window.currentRow)` | all rows so far: running total |
| `rowsBetween(-2, 0)` | this row and the 2 before it: moving window of 3 **rows** |
| `rangeBetween(-6, 0)` on a day number | rows whose order value is within 6 of this one: last 7 **days** |
| no `orderBy` | the whole partition: e.g. share of a customer's total |

Spark's default frame when you `orderBy` is `rangeBetween(unboundedPreceding, currentRow)`, which
treats rows with the same order value as one step (ties are summed together). Write the frame out
explicitly; it removes the doubt.

### 3.6 Moving window over time, not rows

"Revenue of the last 7 days" must count days, not rows, because some days have no orders. Order by a
number (days since a fixed date) and use `rangeBetween`:

```python run
daily = (per_order.groupBy(F.to_date("order_ts").alias("day"))
         .agg(F.sum("total").alias("revenue"))
         .withColumn("day_num", F.datediff("day", F.lit("2024-01-01").cast("date"))))
last7 = Window.orderBy("day_num").rangeBetween(-6, 0)
(daily.withColumn("revenue_7d", F.round(F.sum("revenue").over(last7), 2))
 .where(F.col("day") >= F.lit("2024-03-01").cast("date"))
 .orderBy("day").drop("day_num").show(6))
```

<!-- result -->
```text
+----------+-------+----------+
|       day|revenue|revenue_7d|
+----------+-------+----------+
|2024-03-05|  930.0|     930.0|
|2024-03-07|   90.0|    1020.0|
|2024-03-12|  550.0|     640.0|
|2024-03-20|   40.0|      40.0|
|2024-04-02|  160.0|     160.0|
|2024-04-05|  320.0|     480.0|
+----------+-------+----------+
only showing top 6 rows
```
<!-- /result -->

`rangeBetween` needs a numeric order column, which is why you order by `day_num`, not by the date.

### 3.7 Share of total: a window with no order

```python run
whole_customer = Window.partitionBy("customer_id")
(per_order
 .withColumn("pct_of_customer", F.round(100 * F.col("total") / F.sum("total").over(whole_customer), 1))
 .where(F.col("customer_id") == 1)
 .orderBy("order_ts").show())
```

<!-- result -->
```text
+-----------+--------+-------------------+-----+---------------+
|customer_id|order_id|           order_ts|total|pct_of_customer|
+-----------+--------+-------------------+-----+---------------+
|          1|     101|2024-01-10 09:15:00|920.0|           70.8|
|          1|     102|2024-01-25 18:40:00| 60.0|            4.6|
|          1|     109|2024-03-07 21:30:00| 90.0|            6.9|
|          1|     116|2024-05-03 09:00:00|230.0|           17.7|
+-----------+--------+-------------------+-----+---------------+
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Do this instead |
|---|---|---|
| `row_number` without a tie-breaker | a different row wins on each run | add a unique column to `orderBy` |
| `dropDuplicates` to keep the latest | arbitrary row kept | `row_number` over `orderBy(desc(ts))` |
| a window without `partitionBy` on big data | everything in one task, out of memory | partition by a key; or aggregate first |
| relying on the default frame with ties | running total jumps by several rows at once | write `rowsBetween(...)` |
| `rowsBetween(-6, 0)` for "last 7 days" | counts 7 rows, not 7 days | `rangeBetween(-6, 0)` on a day number |
| filtering on a window column in the same `select` | error: not defined yet | `withColumn` first, then `where` |

## 5. Recap

- `Window.partitionBy(...).orderBy(...)` plus an optional frame; use it with `.over(w)`.
- `row_number` for dedup and top N (always with a tie-breaker), `lag`/`lead` to compare rows,
  `sum(...).over(frame)` for running and moving totals.
- Rows frames count rows; range frames count values of the order column.
- Every `partitionBy` is a shuffle; a window without one runs in a single task.

## 6. Check yourself

1. Keep the latest row per `order_id` from a CDC feed with columns `order_id, updated_at, op`. If two
   rows tie on `updated_at`, prefer `op = 'U'` over `'I'`. Write the window.
2. Why is `rowsBetween(-2, 0)` a 3-row window and not a 2-row one?
3. A running total sums 920, 60, 90 for one customer, but shows 1070 on the second row. What happened?
4. What is the difference between `groupBy("customer_id").agg(F.sum("total"))` and `F.sum("total").over(Window.partitionBy("customer_id"))`?

<details><summary>Answers</summary>

1. `Window.partitionBy("order_id").orderBy(F.desc("updated_at"), F.desc(F.col("op") == "U"))` then
   `row_number() == 1`. (`desc` of a boolean puts `true` first.)
2. It includes the current row (0) and the two before it (-2, -1).
3. The second and third rows tie on the order column, and the default range frame treats tied rows as
   one step, so both get the sum including the third. Use `rowsBetween(unboundedPreceding, currentRow)`
   and a unique tie-breaker.
4. `groupBy` returns one row per customer; the window keeps every row and adds the customer total to each.
</details>

## 7. Practice

`exercises/medium.py`: `top_product_per_category`, `monthly_revenue_change`, `latest_city`,
`running_revenue`. Hard: `top_n_per_group` and `clean_orders` in `transformations.py`.
