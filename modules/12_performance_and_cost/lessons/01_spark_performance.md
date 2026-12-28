# Lesson 1 · Spark performance: shuffles, joins, skew, partitions and caching

<!-- delta -->

**Time:** 3 h · **You will be able to:** read a plan, predict where a job spends its time, and fix skew, shuffles, small files and slow UDFs, the questions every PySpark interview reaches.

---

## 1. Why this matters

After one coding question, a PySpark interview moves to "the job is slow, what do you do?". The answer
is a method, not a list of configuration keys.

## 2. The idea

A Spark job reads data, does **narrow** work inside each partition, and pays for every **shuffle**, when
rows must move between executors (joins, `groupBy`, `distinct`, windows, `repartition`). Time goes to
reading too much, shuffling too much, or one task doing far more than the others.

Diagnose in this order: **read less → shuffle less → balance → tune**.

## 3. Step by step

### 3.1 Read the plan

```python run
from pyspark.sql import functions as F

orders = spark.range(200_000).select(
    F.col("id").alias("order_id"), (F.col("id") % 1000).alias("customer_id"), (F.col("id") % 97).alias("amount"))
customers = spark.range(1000).select(F.col("id").alias("customer_id"), (F.col("id") % 5).alias("segment"))

def operators(df):
    import re
    plan = df._jdf.queryExecution().executedPlan().toString()
    names = re.findall(r"(BroadcastHashJoin|SortMergeJoin|ShuffledHashJoin|BroadcastNestedLoopJoin"
                       r"|Exchange hashpartitioning|BroadcastExchange|BatchEvalPython|ArrowEvalPython)", plan)
    print(names)

operators(orders.groupBy("customer_id").count())
```

<!-- result -->
```text
['Exchange hashpartitioning']
```
<!-- /result -->

`Exchange hashpartitioning` **is** the shuffle. In real work use `df.explain("formatted")` and the Spark
UI; the helper only keeps this page short.

### 3.2 Join strategies

```python run
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
operators(orders.join(customers, "customer_id"))
```

<!-- result -->
```text
['SortMergeJoin', 'Exchange hashpartitioning', 'Exchange hashpartitioning']
```
<!-- /result -->

```python run
operators(orders.join(F.broadcast(customers), "customer_id"))
spark.conf.unset("spark.sql.autoBroadcastJoinThreshold")
```

<!-- result -->
```text
['BroadcastHashJoin', 'BroadcastExchange']
```
<!-- /result -->

| Strategy | When | Cost |
|---|---|---|
| **broadcast hash** | one side is small | no shuffle of the big side |
| **sort merge** | two big sides | shuffle and sort both |
| shuffle hash | one side much smaller, but too big to broadcast | shuffle both, no sort |
| broadcast nested loop | no equality condition | rows × rows: avoid |

**AQE** (adaptive query execution, on by default) uses real sizes at run time: it can switch to a
broadcast join, merge tiny shuffle partitions and split skewed ones.

### 3.3 Skew

```python run
skewed = orders.withColumn("customer_id", F.when(F.col("order_id") % 10 < 8, 7).otherwise(F.col("customer_id")))
(skewed.groupBy("customer_id").count()
 .orderBy(F.desc("count"), "customer_id").show(3))
```

<!-- result -->
```text
+-----------+------+
|customer_id| count|
+-----------+------+
|          7|160000|
|          8|   200|
|          9|   200|
+-----------+------+
only showing top 3 rows
```
<!-- /result -->

One key holds 80% of the rows, so one task does 80% of the work: the stage waits for it. Fixes, in order:

1. filter or handle the hot key separately (is it a NULL or a default value?);
2. broadcast the other side;
3. let AQE split the skewed partition;
4. **salt** the key: add a random suffix on the big side and replicate the small side.

```python run
SALTS = 8
big = skewed.withColumn("salt", (F.col("order_id") % SALTS))
small = customers.crossJoin(spark.range(SALTS).withColumnRenamed("id", "salt"))
joined = big.join(small, ["customer_id", "salt"])
print("rows:", joined.count(), "| largest (key, salt) group:",
      big.groupBy("customer_id", "salt").count().agg(F.max("count")).first()[0])
```

<!-- result -->
```text
rows: 200000 | largest (key, salt) group: 20000
```
<!-- /result -->

The result is the same and the hot key is now eight smaller tasks.

### 3.4 Partitions

```python run
df = orders.repartition(16)
print(df.rdd.getNumPartitions(), df.coalesce(4).rdd.getNumPartitions(), df.repartition(64).rdd.getNumPartitions())
```

<!-- result -->
```text
16 4 64
```
<!-- /result -->

| | `repartition(n)` | `coalesce(n)` |
|---|---|---|
| shuffle | yes | no |
| direction | up or down, balanced | down only, can be uneven |
| use | before a wide stage, or to fix imbalance | before writing fewer files |

`spark.sql.shuffle.partitions` is 200 by default. Aim for partitions of roughly 100 to 200 MB; AQE
merges small ones for you.

### 3.5 Caching

```python run
base = orders.join(customers, "customer_id").cache()
print(base.count(), base.storageLevel.useMemory)
print(base.groupBy("segment").count().count())
base.unpersist()
print(base.storageLevel.useMemory)
```

<!-- result -->
```text
200000 True
5
False
```
<!-- /result -->

Cache when the **same** expensive result is used several times. It is lazy (filled by the first action),
takes executor memory and can make a job slower if used once.

### 3.6 Python UDFs

```python run
from pyspark.sql.functions import pandas_udf, udf

slow = udf(lambda x: x * 2, "long")
vectorised = pandas_udf(lambda s: s * 2, "long")

operators(orders.select(slow("amount")))
operators(orders.select(vectorised("amount")))
operators(orders.select(F.col("amount") * 2))
```

<!-- result -->
```text
['BatchEvalPython']
['ArrowEvalPython']
[]
```
<!-- /result -->

| Choice | How data moves | Optimiser |
|---|---|---|
| built-in function | stays in the JVM | can optimise |
| pandas UDF (Arrow) | batches to Python | black box |
| Python UDF | row by row to Python | black box |

### 3.7 Read less

| Technique | Effect |
|---|---|
| select only needed columns | Parquet reads only those columns |
| filter early on partition or cluster columns | files are skipped |
| no function around the filtered column | pushdown keeps working |
| `OPTIMIZE` small files | fewer requests, less overhead (module 05) |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| raising executor memory first | cost goes up, skew remains | diagnose first |
| `coalesce(1)` on big data | one task does all the work | let it write several files |
| broadcasting a large table | out of memory | keep it small or let AQE decide |
| `count()` calls left for debugging | extra full jobs | remove them |
| caching everything | evictions and slower stages | cache what is reused |

## 5. Recap

- Shuffles and skew explain most slow jobs.
- Broadcast the small side; let AQE work; salt what remains.
- Built-ins over pandas UDFs over Python UDFs.
- Measure in the Spark UI before and after.

## 6. Check yourself

1. 199 tasks finish in seconds and one takes 30 minutes. What is it and what do you do?
2. Difference between `repartition` and `coalesce`?
3. When does Spark choose a broadcast join, and when is that dangerous?
4. Why is a Python UDF slower than a built-in?

<details><summary>Answers</summary>

1. Skew. Find the hot key, then filter or isolate it, broadcast the other side, rely on AQE skew join,
   or salt.
2. `repartition` shuffles and balances in either direction; `coalesce` only merges, without a shuffle.
3. When one side is estimated below the threshold (10 MB by default) or hinted. Dangerous when the
   estimate is wrong or the table grows: the driver and executors run out of memory.
4. Rows are serialised to a Python process and back, and Catalyst cannot look inside the function.
</details>

## 7. Practice

`exercises/perf.py`: join strategy, skew report, salted join, target file count.
