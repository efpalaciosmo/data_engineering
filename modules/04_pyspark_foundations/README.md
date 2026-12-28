# Module 04 · Spark and PySpark foundations

> **Goal:** understand what Spark does with your code (so you can predict cost and debug it) and
> become fluent in the DataFrame API. MMDS chapter 2 (MapReduce) gives you the computational model;
> the Spark docs give you the API.

**Time:** ~12 h · **Runs locally** (Java 17/21 + `pip install -e ".[dev]"`).

## 1. Theory

### 1.1 MapReduce, the ancestor (MMDS ch. 2)
A MapReduce job is three steps over key-value pairs:
1. **Map**: each input element → zero or more `(k, v)` pairs (embarrassingly parallel).
2. **Shuffle / group by key**: all pairs with the same `k` are sent to the same reducer. This is the
   only step that moves data across the network.
3. **Reduce**: combine the values of each key. If the reduce function is associative and commutative,
   a **combiner** can pre-aggregate on the map side and shrink the shuffle.

MMDS 2.5 models algorithms by **communication cost** (total size of data moved between tasks) rather
than CPU, because in a cluster moving bytes dominates. Keep that lens: *in Spark, performance work is
mostly about avoiding or shrinking shuffles.* Matrix-vector multiplication (MMDS 2.3.1) is exercise 7:
map emits $(i, m_{ij} v_j)$, reduce sums by $i$, i.e. $x_i = \sum_j m_{ij} v_j$.

### 1.2 Spark architecture
- **Driver**: runs your program, builds the plan, schedules tasks. **Executors**: JVM processes on
  workers that run tasks and cache data. A **task** processes one **partition**.
- **Lazy evaluation**: transformations (`select`, `filter`, `join`, `groupBy`) only build a logical
  plan; **actions** (`count`, `collect`, `write`, `show`) trigger execution.
- **Narrow** transformations (filter, select, map) need no data movement; **wide** ones
  (groupBy, join, distinct, orderBy, repartition) need a **shuffle**, which splits the job into
  **stages**. Job → stages (separated by shuffles) → tasks (one per partition).
- **Catalyst** optimizer: analyzed plan → optimized logical plan (predicate pushdown, column pruning,
  constant folding) → physical plan (join strategy) → code generation (**Tungsten**).
  `df.explain("formatted")` shows it. **AQE** (adaptive query execution) re-optimizes at runtime
  using real shuffle statistics (coalesces partitions, switches to broadcast joins, splits skewed partitions).

### 1.3 APIs
- **RDD**: low-level, functional, no optimizer. Know it for interviews and MMDS-style algorithms, but
  **serverless compute and Databricks Free Edition use Spark Connect, which does not support RDDs**.
- **DataFrame / Spark SQL**: same engine, same optimizer. Choose by readability; mixing is fine
  (`df.createOrReplaceTempView`, `spark.sql`, `F.expr`).
- **Schemas**: always declare schemas for production reads (inference scans data and guesses wrong).
  Nested types: `struct`, `array`, `map`; access with `col("a.b")`, `explode`, `transform`, `filter`
  (higher-order functions), `inline`.
- **ANSI mode** is on by default in Spark 4 (and Databricks): `cast("long")` on `'x'` raises an error
  instead of returning NULL. Use `try_cast` (or `try_to_timestamp`, `try_divide`) where bad input is
  expected, and let real bugs fail loudly. Exercise 3 hits this.
- **UDFs**: Python UDFs serialize rows to a Python worker (slow). Prefer built-in functions; if you
  must, use **pandas UDFs** (Arrow, vectorized). In Spark 4 also Arrow-optimized Python UDFs.

### 1.4 Joins (deep dive in module 12)
Broadcast hash join (small side copied to every executor, no shuffle of the big side) vs sort-merge
join (both sides shuffled by key). In an outer join only the *non-preserved* side can be broadcast:
in `customers LEFT JOIN orders`, Spark can broadcast `orders`, not `customers`. A common fix is
**aggregate before join** (exercise 6).

### 1.5 Reading the Spark UI
Run any exercise, open http://localhost:4040 while the session is alive: Jobs → Stages → task
metrics (duration, shuffle read/write, spill). You'll use it heavily in module 12.

## 2. Exercises (`exercises/transformations.py`)
```bash
pytest modules/04_pyspark_foundations -q
```
1. `word_count_rdd` – classic MapReduce with RDDs (flatMap → map → reduceByKey).
2. `word_count_df` – same with DataFrames. Compare `explain()` of both.
3. `clean_orders` – casting, trimming, null handling, dedup to the latest version.
4. `top_n_per_group` – windows in the DataFrame API.
5. `explode_order_items` – nested JSON (struct + array of struct) to a flat table.
6. `customer_ltv` – left join + aggregation that keeps customers with no orders.
7. `matrix_vector` – MMDS 2.3.1 as joins and aggregations.

**Stretch:** rewrite exercise 2 of module 01 (running and moving averages) in PySpark with
`Window.partitionBy(...).orderBy(...).rangeBetween(...)` (hint: order by a day number, not a date).

## 3. Resources
- MMDS ch. 2 (sections 2.1–2.3 and 2.5): http://www.mmds.org/
- [PySpark API reference](https://spark.apache.org/docs/latest/api/python/reference/index.html) and the
  [Spark SQL guide](https://spark.apache.org/docs/latest/sql-programming-guide.html)
- *Learning Spark*, 2nd ed. (free PDF from Databricks), ch. 3–4 and 7; *Spark: The Definitive Guide* ch. 15–19.
- Databricks Academy "Apache Spark Developer" learning path (free self-paced): https://www.databricks.com/learn/training/catalog

## 4. Certification mapping
Databricks Associate §3 (combine DataFrames, manipulate columns, dedupe/aggregate, basic tuning);
Databricks Pro §3 (window functions, joins at scale); DP-750 "cleanse, transform and load";
DP-700 "transform data by using PySpark".
