# Module 04 · Spark and PySpark foundations

> **Goal:** write the PySpark that data engineering jobs are made of, fluently and without guessing,
> and understand what Spark does with it well enough to predict what is slow. MMDS chapter 2
> (MapReduce) gives the model; the Spark docs give the API.

**Time:** about 10 h (week 2 of the 8-week plan) · **Runs locally in seconds** with Krishiv
(`make test-fast`), and on Databricks Free Edition for the real thing.

## Where to run PySpark

Your question was whether PySpark should run locally or on Databricks. Short answer: **learn and
build on Databricks Free Edition, test locally.** Lesson 1, section 3.1 has the table. In practice:

- **Lessons and graded exercises:** locally. Every output in the lessons was produced by running the
  code (on Krishiv, and checked to be identical on local Spark). `DE_ENGINE=krishiv` grades all easy
  and medium exercises in about 2 seconds with no Java.
- **Notebooks, pipelines, jobs, Unity Catalog, the exams:** Databricks Free Edition (module 10) and the
  Fabric trial (module 11). Paste your solved exercise functions into a notebook there and run them on
  `samples.*` data.
- **Streaming, `DeltaTable`, RDDs:** local Spark (JVM) or Databricks; Krishiv is batch only.

## How to study this module

1. Read a lesson top to bottom and run its code (copy the blocks into a notebook or a Python shell
   with `spark = de_course.spark.get_spark()`). Change something and predict the output first.
2. Answer **Check yourself** without looking, then open the answers.
3. Do the exercises the lesson's **Practice** section lists, easy first. Grade them:
   ```bash
   DE_ENGINE=krishiv uv run pytest modules/04_pyspark_foundations -k easy     # fast, no JVM
   uv run pytest modules/04_pyspark_foundations                                # everything, local Spark
   ```
4. Keep [cheatsheet.md](cheatsheet.md) open, and close it for the last exercise of each level.

## Lessons
| # | Lesson | You will be able to |
|---|---|---|
| 1 | [How Spark runs your code](lessons/01_how_spark_runs.md) | explain lazy evaluation, stages and shuffles; read a plan; MapReduce (MMDS 2) |
| 2 | [DataFrame basics](lessons/02_dataframe_basics.md) | select, filter, NULLs, `when`, casting under ANSI, strings, dates |
| 3 | [Aggregations and joins](lessons/03_aggregations_and_joins.md) | aggregate at the right grain, join types, fan-out, broadcast, pivot |
| 4 | [Window functions](lessons/04_window_functions.md) | dedupe, top N, lag/lead, running and moving totals |
| 5 | [Schemas, files, nested JSON, UDFs](lessons/05_nested_data_files_udfs.md) | explicit schemas, corrupt records, explode, higher-order functions, writing files, UDFs |

## Exercises (24, easy to hard)

All easy and medium exercises take `t`, the course tables as DataFrames (the same data as module 01's
SQL), so you can solve a question in SQL first and then in PySpark.

| Level | File | Exercises | Lessons |
|---|---|---|---|
| Easy (8) | [exercises/easy.py](exercises/easy.py) | `colombian_customers`, `recent_completed_orders`, `line_totals`, `email_status`, `price_bands`, `orders_per_status`, `revenue_by_category`, `clean_refunds` | 2, 3 |
| Medium (9) | [exercises/medium.py](exercises/medium.py) | `order_totals`, `customers_without_orders`, `customer_summary`, `top_product_per_category`, `monthly_revenue_change`, `latest_city`, `running_revenue`, `status_by_month`, `payment_mismatches` | 3, 4 |
| Hard (7) | [exercises/transformations.py](exercises/transformations.py) | `word_count_rdd` (JVM only), `word_count_df`, `clean_orders`, `top_n_per_group`, `explode_order_items`, `customer_ltv`, `matrix_vector` (MMDS 2.3.1) | 1 to 5 |

Tests: `tests/test_graded.py` compares your easy and medium results with the reference (columns,
rows, order); `tests/test_transformations.py` grades the hard ones. Solutions are in
`solutions/04_pyspark_foundations/`; read one only after a real attempt, then rewrite it from memory
the next day.

**Stretch:** solve SQL exercises `m05_month_over_month` and `h08_session_funnel` from module 01 in PySpark.

## Resources
- MMDS ch. 2 (sections 2.1 to 2.3 and 2.5): http://www.mmds.org/
- [PySpark API reference](https://spark.apache.org/docs/latest/api/python/reference/index.html),
  [Spark SQL guide](https://spark.apache.org/docs/latest/sql-programming-guide.html)
- Microsoft Learn, DP-750 path: "Transform data with Apache Spark in Azure Databricks";
  DP-700 path: "Use Apache Spark in Microsoft Fabric".
- Databricks Academy "Data Engineering with Databricks" (free self-paced in the customer academy).

## Certification mapping
Databricks Associate: DataFrame transformations, joins, aggregation, deduplication, nested data.
Databricks Professional: windows, joins at scale, UDF trade-offs. DP-750: "cleanse, transform and
load data". DP-700: "transform data by using PySpark and Spark SQL".
