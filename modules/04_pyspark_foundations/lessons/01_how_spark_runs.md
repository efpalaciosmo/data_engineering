# Lesson 1 · How Spark runs your code

<!-- spark -->

**Time:** 1.5 h · **You will be able to:** explain what happens between `df.groupBy(...)` and a
result, read a physical plan, spot the shuffles in it, and say where your code should run.

---

## 1. Why this matters

Every Spark interview has a version of "what happens when you call `.count()`?" and every slow job
you will fix comes down to the same answer: data moved between machines. You don't need to know
Spark's internals. You need a mental model good enough to predict which line of your code costs money.

## 2. The idea in one picture

```text
your code ──> logical plan ──> optimized plan ──> physical plan ──> stages ──> tasks
 (lazy)        (what)           (Catalyst)          (how)           (split at   (one per
                                                                     shuffles)   partition)
```

- Your DataFrame code only **describes** a computation. Nothing runs until an **action**
  (`show`, `count`, `collect`, `write`) asks for a result.
- Data is split into **partitions**. One **task** processes one partition. Tasks run in parallel on
  **executors**; the **driver** plans and schedules them.
- Some steps need rows with the same key on the same machine (group by, join, distinct, order by).
  Spark then **shuffles**: every task writes its rows to disk by key and the next stage reads them
  over the network. A shuffle is the expensive part, and it is where a job is cut into **stages**.

## 3. Step by step

### 3.1 Where your code runs (local vs Databricks)

You asked whether PySpark should run locally or on Databricks. Both, for different jobs:

| Where | Use it for | Why |
|---|---|---|
| **Databricks Free Edition** (serverless) | the real work: notebooks, Lakeflow pipelines, Jobs, Unity Catalog, the exam topics | it is the platform you are certified on and will use at work |
| **Fabric trial** (Spark notebooks) | the Fabric side: Lakehouse, notebooks, pipelines | DP-700 |
| **Local Krishiv** (`DE_ENGINE=krishiv`) | these lessons and the graded tests, in seconds, offline | no JVM, starts instantly; batch DataFrames and SQL only |
| **Local Spark** (JVM) | streaming, `DeltaTable`, RDDs and the Spark UI | full engine, slower to start |

The code is the same pyspark code everywhere. On Databricks a `spark` session already exists in
every notebook; locally the course gives you one with `de_course.spark.get_spark()`. The outputs on
this page were produced by Krishiv, and local Spark prints the same tables.

Load the course data. It is the same retail data you queried with SQL in module 01:

```python run
from pyspark.sql import functions as F
from de_course.datasets import retail

t = retail(spark)          # dict of DataFrames, also registered as SQL views
orders, customers = t["orders"], t["customers"]
print(sorted(t))
orders.printSchema()
```

<!-- result -->
```text
['customer_snapshots', 'customers', 'newsletter_subscribers', 'order_items', 'orders', 'payments', 'products', 'raw_refunds', 'stores', 'web_events']
root
 |-- order_id: integer (nullable = true)
 |-- customer_id: integer (nullable = true)
 |-- store_id: integer (nullable = true)
 |-- order_ts: timestamp (nullable = true)
 |-- status: string (nullable = true)
```
<!-- /result -->

### 3.2 Transformations are lazy, actions run

```python run
completed = orders.where(F.col("status") == "completed")   # transformation: nothing runs
by_customer = completed.groupBy("customer_id").count()       # transformation: nothing runs
print(type(by_customer).__name__, "built, no data read yet")
print("rows:", by_customer.count())                          # action: now Spark runs the plan
```

<!-- result -->
```text
DataFrame built, no data read yet
rows: 9
```
<!-- /result -->

Laziness is what lets Spark optimize the **whole** chain: it sees the filter and the group by
together, reads only the columns it needs, and pushes the filter down to the scan.

| Transformations (lazy, return a DataFrame) | Actions (run a job) |
|---|---|
| `select`, `withColumn`, `where`, `join`, `groupBy().agg`, `orderBy`, `distinct`, `union` | `show`, `count`, `collect`, `take`, `first`, `toPandas`, `write...save`, `saveAsTable` |

A common surprise: calling two actions on the same DataFrame runs the plan **twice**. If an
expensive DataFrame feeds several actions, write it to a table once (or `cache()` it, lesson 12).

### 3.3 Narrow and wide transformations

- **Narrow**: each output partition needs one input partition. `select`, `where`, `withColumn`,
  `union`. No data moves; Spark fuses them into one step.
- **Wide**: an output partition needs rows from many input partitions. `groupBy`, `join` (unless one
  side is broadcast), `distinct`, `orderBy`, `repartition`, window functions with `partitionBy`.
  These cause a **shuffle** and start a new stage.

### 3.4 Read a physical plan

`explain()` prints the plan Spark will run. Here is the plan for "completed orders per country"
from local Spark 4.0 (Krishiv's plans use other names, so this block is static text, not run):

```python
q = (orders.where(F.col("status") == "completed")
     .join(customers, "customer_id")
     .groupBy("country").agg(F.count("*").alias("n")))
q.explain()
```

```text
== Physical Plan ==
*(6) HashAggregate(keys=[country#6], functions=[count(1)])
+- Exchange hashpartitioning(country#6, 4)                          <- shuffle 3: by country
   +- *(5) HashAggregate(keys=[country#6], functions=[partial_count(1)])
      +- *(5) Project [country#6]
         +- *(5) SortMergeJoin [customer_id#17], [customer_id#3], Inner
            :- *(2) Sort [customer_id#17 ASC NULLS FIRST]
            :  +- Exchange hashpartitioning(customer_id#17, 4)      <- shuffle 1: orders by key
            :     +- *(1) Project [customer_id#17]
            :        +- *(1) Filter ((isnotnull(status#20) AND (status#20 = completed)) ...
            :           +- *(1) Scan ExistingRDD[order_id#16,customer_id#17,...]
            +- *(4) Sort [customer_id#3 ASC NULLS FIRST]
               +- Exchange hashpartitioning(customer_id#3, 4)       <- shuffle 2: customers by key
                  +- *(3) Project [customer_id#3, country#6]
                     +- *(3) Scan ExistingRDD[customer_id#3,...,country#6,...]
```

How to read it:
1. Read **bottom up**. The leaves are the scans; the top is the result.
2. Every **`Exchange`** is a shuffle. This plan has three.
3. `Filter` sits right above the scan: the optimizer pushed your `where` down. `Project` lists only
   the columns used later: **column pruning**.
4. `partial_count` then `count`: Spark pre-aggregates inside each partition before the shuffle (the
   MapReduce **combiner**, see 3.6), so it ships one row per country per partition, not every order.
5. `SortMergeJoin`: both sides shuffled by the key and sorted. Fine for two big tables.

Now hint that `customers` is small:

```python
q2 = (orders.where(F.col("status") == "completed")
      .join(F.broadcast(customers), "customer_id")
      .groupBy("country").agg(F.count("*").alias("n")))
```

```text
*(3) HashAggregate(keys=[country#6], functions=[count(1)])
+- Exchange hashpartitioning(country#6, 4)
   +- *(2) HashAggregate(keys=[country#6], functions=[partial_count(1)])
      +- *(2) Project [country#6]
         +- *(2) BroadcastHashJoin [customer_id#17], [customer_id#3], Inner, BuildRight
            :- *(2) Project [customer_id#17]
            :  +- *(2) Filter ((isnotnull(status#20) AND (status#20 = completed)) ...
            :     +- *(2) Scan ExistingRDD[...]
            +- BroadcastExchange HashedRelationBroadcastMode(...)
               +- *(1) Project [customer_id#3, country#6]
```

The two join shuffles are gone: `customers` is copied whole to every executor and `orders` never
moves. One shuffle is left, for the group by. Spark broadcasts automatically when a side is under
`spark.sql.autoBroadcastJoinThreshold` (10 MB by default), and **AQE** (adaptive query execution, on
by default) can switch to a broadcast at runtime once it sees real sizes. On Databricks, the query
profile and the Spark UI show the same operators with row counts and time.

### 3.5 Partitions

```python
spark.conf.get("spark.sql.shuffle.partitions")      # '4' with the course's local session, '200' by default
spark.conf.set("spark.sql.shuffle.partitions", "8") # change it for this session
```

`spark.sql.shuffle.partitions` decides how many partitions a shuffle produces. The default is
200, tuned for clusters; the course sets 4 locally so tiny jobs stay fast. AQE coalesces small
shuffle partitions at runtime, which is why you rarely tune this by hand on Databricks. You will
measure partition sizes and skew in module 12.

### 3.6 MapReduce: the model under all of this (MMDS ch. 2)

A MapReduce job has three steps over key-value pairs:

1. **Map**: each input record becomes zero or more `(key, value)` pairs. Runs in parallel, no communication.
2. **Shuffle**: all pairs with the same key go to the same reducer. The only step that moves data.
3. **Reduce**: combine the values of each key.

If the reduce function is associative and commutative (sum, count, max), a **combiner** can reduce
inside each mapper first, so far less data crosses the network. That is exactly the
`partial_count` you saw in the plan. MMDS 2.5 measures algorithms by **communication cost**, the
total data shipped between tasks, because on a cluster moving bytes costs more than computing.
Keep that lens for the whole course: **performance work in Spark is mostly removing or shrinking shuffles.**

Word count in the DataFrame API is MapReduce in three lines:

```python run
lines = spark.createDataFrame([("the cat sat",), ("the CAT, the hat!",)], "line string")
words = lines.select(F.explode(F.split(F.lower("line"), "[^a-z]+")).alias("word")).where("word != ''")  # map
counts = words.groupBy("word").count()                                                                    # shuffle + reduce
counts.orderBy(F.desc("count"), "word").show()
```

<!-- result -->
```text
+----+-----+
|word|count|
+----+-----+
| the|    3|
| cat|    2|
| hat|    1|
| sat|    1|
+----+-----+
```
<!-- /result -->

Matrix-vector multiplication (MMDS 2.3.1) works the same way: map each non-zero entry to
`(i, m_ij * v_j)` and reduce by `i` with a sum. As a DataFrame: join the matrix to the vector on `j`,
multiply, group by `i`, sum. That is the `matrix_vector` hard exercise.

### 3.7 RDDs, and why you will rarely write them

The RDD API (`sc.parallelize`, `map`, `reduceByKey`) is the low-level API under DataFrames. It has no
optimizer, and **serverless compute, Databricks Free Edition and Spark Connect don't support it.**
Know it for interviews and for MMDS-style algorithms; write DataFrames at work. The hard exercise
`word_count_rdd` needs the JVM engine for this reason.

## 4. Common mistakes

| Mistake | What happens | Do this instead |
|---|---|---|
| `df.count()` "just to check" in production code | a full extra job each time | count in tests, or log counts from the write's metrics |
| calling `collect()` on a big DataFrame | every row travels to the driver; out of memory | `show(20)`, `limit`, or write to a table |
| thinking `where` after `join` is slower than before | Catalyst pushes filters down for you | write the clearest code, then check `explain()` |
| broadcasting a big table | executors run out of memory | broadcast only small dimension tables (MBs, not GBs) |
| leaving 200 shuffle partitions on a laptop | hundreds of tiny tasks, slow tests | set it low locally; let AQE handle clusters |

## 5. Recap

- Transformations build a plan; actions run it. Two actions run the plan twice.
- Narrow transformations stay in a stage; wide ones shuffle and start a new stage.
- In `explain()`, read bottom up and count the `Exchange` nodes. Broadcasting a small side removes
  the join shuffles.
- Real work runs on Databricks (and Fabric); local engines are for fast tests and these lessons.

## 6. Check yourself

1. Which of these trigger a job: `withColumn`, `count`, `join`, `write.saveAsTable`, `orderBy`?
2. A plan has `HashAggregate(partial_count)` under an `Exchange`. What does that save?
3. You join a 2 TB fact table to a 5 MB dimension. Which join do you expect, and how many shuffles for the join?
4. Why can't you run `sc.parallelize` on Databricks Free Edition?

<details><summary>Answers</summary>

1. `count` and `write.saveAsTable`. The others are lazy (`orderBy` alone doesn't run anything until an action).
2. It pre-aggregates within each partition (a combiner), so the shuffle carries one row per key per
   partition instead of every input row.
3. A broadcast hash join (the dimension is far under the 10 MB threshold): zero shuffles for the join.
4. Free Edition is serverless and uses Spark Connect, which doesn't expose the RDD API or `SparkContext`.
</details>

## 7. Practice

Hard exercises `word_count_df`, `word_count_rdd` (JVM only) and `matrix_vector` in
`exercises/transformations.py`. On Databricks Free Edition, run the 3.4 query in a notebook and open
the query profile: find the exchanges.
