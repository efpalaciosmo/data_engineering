# Lesson 3 · Aggregations and joins

<!-- spark -->

**Time:** 2 h · **You will be able to:** aggregate at the right grain, choose the join type for the
question, avoid duplicated totals, and tell when Spark will broadcast a join.

---

## 1. Why this matters

Group by and join are where pipelines get both **wrong** (a join on a non-unique key repeats rows
and inflates every sum, with no error) and **slow** (both are wide transformations: they shuffle).
Module 01, lesson 3 taught the logic in SQL. This lesson is the PySpark version plus what it costs.

## 2. The idea: say the grain, then aggregate, then join

1. Say what one row of each input means (its **grain**): one order, one order line, one payment.
2. **Aggregate child tables to the grain you need before joining** them to each other.
3. Join, and check the row count is what the grain predicts.

## 3. Step by step

```python run
from pyspark.sql import functions as F
from de_course.datasets import retail

t = retail(spark)
customers, orders, items, payments, products = (
    t["customers"], t["orders"], t["order_items"], t["payments"], t["products"])
line_total = F.col("quantity") * F.col("unit_price") * (F.lit(1) - F.col("discount"))
```

### 3.1 groupBy and agg

`groupBy(...).agg(...)` with named results. Always `alias` the aggregates; the default names
(`sum(amount)`) are awkward to use later.

```python run
(orders.groupBy("status")
 .agg(F.count("*").alias("n_orders"),
      F.countDistinct("customer_id").alias("n_customers"),
      F.min("order_ts").alias("first_order"))
 .orderBy(F.desc("n_orders"))
 .show())
```

<!-- result -->
```text
+---------+--------+-----------+-------------------+
|   status|n_orders|n_customers|        first_order|
+---------+--------+-----------+-------------------+
|completed|      15|          9|2024-01-10 09:15:00|
|cancelled|       2|          2|2024-01-28 11:05:00|
| returned|       1|          1|2024-03-02 08:45:00|
+---------+--------+-----------+-------------------+
```
<!-- /result -->

| SQL | PySpark |
|---|---|
| `COUNT(*)` / `COUNT(col)` | `F.count("*")` / `F.count("col")` (skips NULLs) |
| `COUNT(DISTINCT col)` | `F.countDistinct("col")`; on big data `F.approx_count_distinct` |
| `SUM`, `AVG`, `MIN`, `MAX` | `F.sum`, `F.avg`, `F.min`, `F.max` |
| `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` | `F.sum(F.when(cond, 1).otherwise(0))` or `F.count_if(cond)` |
| `HAVING n > 1` | `.where(F.col("n") > 1)` after `agg` |
| median | `F.median("x")`, `F.percentile_approx("x", 0.5)` |

Revenue per order, at the order grain:

```python run
order_totals = items.groupBy("order_id").agg(
    F.sum("quantity").alias("n_items"),
    F.round(F.sum(line_total).cast("double"), 2).alias("total"),
)
order_totals.orderBy("order_id").show(5)
```

<!-- result -->
```text
+--------+-------+-----+
|order_id|n_items|total|
+--------+-------+-----+
|     101|      3|920.0|
|     102|      3| 60.0|
|     103|      1|400.0|
|     104|      3|280.0|
|     105|      3|120.0|
+--------+-------+-----+
only showing top 5 rows
```
<!-- /result -->

Notice the cast to double: `decimal * decimal` stays decimal with more digits. Keep money as decimal
in tables; cast only for display or tests.

### 3.2 Join types

`df.join(other, on, how)`. With `on="customer_id"` (a column name or a list of names) the key appears
once in the result. With an expression you keep both copies and must disambiguate.

| `how=` | Keeps | Typical question |
|---|---|---|
| `"inner"` (default) | matching rows | orders with their customer |
| `"left"` | every left row, NULLs when no match | every customer, with orders if any |
| `"full"` | everything from both | reconcile two systems |
| `"left_anti"` | left rows with **no** match | customers who never ordered |
| `"left_semi"` | left rows with **a** match, left columns only, no duplicates | customers who ordered at least once |
| `"cross"` | every pair (use `crossJoin`) | a date spine times stores |

```python run
print("customers who never ordered:")
customers.join(orders, "customer_id", "left_anti").select("customer_id", "name").show()

print("customers with at least one cancelled order (semi: no duplicates, no extra columns):")
customers.join(orders.where(F.col("status") == "cancelled"), "customer_id", "left_semi") \
    .select("customer_id", "name").show()
```

<!-- result -->
```text
customers who never ordered:
+-----------+----------+
|customer_id|      name|
+-----------+----------+
|         10|Nadia Khan|
+-----------+----------+

customers with at least one cancelled order (semi: no duplicates, no extra columns):
+-----------+----------+
|customer_id|      name|
+-----------+----------+
|          2|Luis Perez|
|          6|Pedro Ruiz|
+-----------+----------+
```
<!-- /result -->

`left_anti` is the PySpark `NOT EXISTS`. It handles NULL keys correctly, unlike the `NOT IN` trap
from SQL lesson 3.

### 3.3 Fan-out: the silent wrong total

`orders` has one row per order, `payments` can have several per order, and `items` several per
order. Join all three and every item is repeated once per payment:

```python run
completed = orders.where(F.col("status") == "completed")
wrong = (completed.join(items, "order_id").join(payments, "order_id")
         .agg(F.round(F.sum(line_total).cast("double"), 2).alias("revenue")))
right = (completed.join(items, "order_id")
         .agg(F.round(F.sum(line_total).cast("double"), 2).alias("revenue")))
print("wrong:", wrong.first()["revenue"], "  right:", right.first()["revenue"])
```

<!-- result -->
```text
wrong: 6280.0   right: 5450.0
```
<!-- /result -->

Orders 104 and 110 have two payments each, so their lines count twice. The fix is the idea from
section 2: aggregate `items` and `payments` to the order grain **separately**, then join the
aggregates on `order_id` (one row each side, no fan-out):

```python run
paid = payments.groupBy("order_id").agg(F.sum("amount").cast("double").alias("paid"))
check = (completed.select("order_id")
         .join(order_totals, "order_id", "left")
         .join(paid, "order_id", "left")
         .withColumn("diff", F.round(F.col("paid") - F.col("total"), 2)))
check.orderBy("order_id").show(6)
print("rows:", check.count(), "= completed orders:", completed.count())
```

<!-- result -->
```text
+--------+-------+-----+-----+----+
|order_id|n_items|total| paid|diff|
+--------+-------+-----+-----+----+
|     101|      3|920.0|920.0| 0.0|
|     102|      3| 60.0| 60.0| 0.0|
|     104|      3|280.0|280.0| 0.0|
|     105|      3|120.0|120.0| 0.0|
|     106|      2|570.0|570.0| 0.0|
|     108|      2|930.0|930.0| 0.0|
+--------+-------+-----+-----+----+
only showing top 6 rows
rows: 15 = completed orders: 15
```
<!-- /result -->

The last line is the habit to keep: **after a join, check the row count against the grain.** In
production that check is a data quality test (module 09).

### 3.4 Ambiguous columns after an expression join

```python run
c, o = customers.alias("c"), orders.alias("o")
joined = c.join(o, F.col("c.customer_id") == F.col("o.customer_id"), "left")
joined.select("c.customer_id", "c.name", "o.order_id", "o.status").orderBy("o.order_id").show(4)
```

<!-- result -->
```text
+-----------+----------+--------+---------+
|customer_id|      name|order_id|   status|
+-----------+----------+--------+---------+
|         10|Nadia Khan|    NULL|     NULL|
|          1| Ana Gomez|     101|completed|
|          1| Ana Gomez|     102|completed|
|          2|Luis Perez|     103|cancelled|
+-----------+----------+--------+---------+
only showing top 4 rows
```
<!-- /result -->

With an expression join both `customer_id` columns survive, and `joined.select("customer_id")` is
ambiguous. Alias both sides and prefix columns, or join on the column name (`on="customer_id"`)
whenever the names match.

### 3.5 Broadcast joins: no shuffle for the small side

A normal join shuffles **both** sides by the key. If one side is small, Spark can send a full copy of
it to every executor instead, and the big side never moves (lesson 1, 3.4 showed the plans).

```python
# dimension tables (products, stores, countries) are the usual broadcast candidates
sales = items.join(F.broadcast(products), "product_id")
```

- Spark broadcasts automatically under `spark.sql.autoBroadcastJoinThreshold` (10 MB by default), and
  AQE can decide at runtime using real sizes. Use the hint when you know better than the statistics.
- In an outer join only the side whose rows are **not** all preserved can be broadcast:
  `customers LEFT JOIN orders` can broadcast `orders`, not `customers`.
- Never broadcast something big: every executor must hold it in memory.

### 3.6 Pivot

```python run
(orders.groupBy(F.trunc(F.to_date("order_ts"), "month").alias("month"))
 .pivot("status", ["completed", "cancelled", "returned"])
 .count()
 .fillna(0)
 .orderBy("month")
 .show())
```

<!-- result -->
```text
+----------+---------+---------+--------+
|     month|completed|cancelled|returned|
+----------+---------+---------+--------+
|2024-01-01|        2|        1|       0|
|2024-02-01|        3|        0|       0|
|2024-03-01|        4|        0|       1|
|2024-04-01|        3|        1|       0|
|2024-05-01|        3|        0|       0|
+----------+---------+---------+--------+
```
<!-- /result -->

Pass the list of pivot values. Without it Spark runs an extra job to find the distinct values, and a
new value in the data silently adds a column.

### 3.7 Union

`df1.unionByName(df2)` stacks rows matching columns **by name**. Plain `union` matches by
**position**, so two DataFrames with the same columns in a different order are silently mixed up.
`unionByName(df2, allowMissingColumns=True)` fills missing columns with NULL, useful when a source
adds a column. Like SQL `UNION ALL`, neither removes duplicates; add `.distinct()` if you need that.

## 4. Common mistakes

| Mistake | What happens | Do this instead |
|---|---|---|
| joining two child tables (items, payments) directly | totals multiplied | aggregate each to the parent grain first |
| `count("*")` after a left join to count matches | counts 1 for customers with none | `count("o.order_id")` or `coalesce(n, 0)` after aggregating |
| `union` instead of `unionByName` | columns swapped silently | `unionByName` |
| filtering the right side in `where` after a left join | it becomes an inner join | filter the right DataFrame before joining |
| `F.broadcast` on a large table | executor out of memory | broadcast dimensions only; check sizes |
| `pivot("status")` without values | extra job, unstable columns | `pivot("status", [...])` |

## 5. Recap

- Name your aggregates with `alias`. `count(col)` skips NULLs.
- `left_anti` = what is missing, `left_semi` = has a match, without duplicates.
- Aggregate to the grain, then join. Check the row count after every important join.
- Small dimension tables get broadcast; big-to-big joins shuffle both sides.

## 6. Check yourself

1. Why did the wrong revenue in 3.3 come out higher, and by how much would one order with three payments be counted?
2. Write "number of distinct products each customer bought (completed orders only)".
3. `customers LEFT JOIN orders` then `.where(F.col("status") == "completed")`. What happens to customer 10, and how do you keep them?
4. Which side can Spark broadcast in `orders.join(customers, "customer_id", "left")`?

<details><summary>Answers</summary>

1. Each item row was repeated once per payment row of its order. With three payments, the order's lines count three times.
2. `orders.where(F.col("status") == "completed").join(items, "order_id").groupBy("customer_id").agg(F.countDistinct("product_id").alias("n_products"))`
3. Customer 10 has no orders, so `status` is NULL and the `where` drops them. Filter first:
   `customers.join(orders.where(F.col("status") == "completed"), "customer_id", "left")`.
4. `customers`: the left side (`orders`) is preserved, so only the right side can be broadcast.
</details>

## 7. Practice

`exercises/easy.py`: `orders_per_status`, `revenue_by_category`.
`exercises/medium.py`: `order_totals`, `customers_without_orders`, `customer_summary`,
`status_by_month`, `payment_mismatches`. Hard: `customer_ltv` and `matrix_vector` in `transformations.py`.
