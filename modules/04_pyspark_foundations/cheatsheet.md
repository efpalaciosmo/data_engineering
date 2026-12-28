# PySpark cheat sheet (SQL ↔ PySpark)

```python
from pyspark.sql import functions as F, Window, types as T
```

## Read and write
| Task | PySpark |
|---|---|
| table on Databricks / Fabric | `spark.table("main.silver.orders")` |
| JSON / CSV with a schema | `spark.read.schema(ddl_or_struct).json(path)`, `.option("header", True).csv(path)` |
| keep bad rows | schema with `_corrupt_record string`, mode `PERMISSIVE` (default) |
| Parquet / Delta | `spark.read.parquet(path)`, `spark.read.format("delta").load(path)` |
| write a table | `df.write.mode("overwrite").saveAsTable("main.silver.orders")` |
| SQL on a DataFrame | `df.createOrReplaceTempView("v")`, `spark.sql("SELECT ... FROM v")` |

## Columns and rows
| SQL | PySpark |
|---|---|
| `SELECT a, b AS c` | `df.select("a", F.col("b").alias("c"))` |
| add / replace a column | `df.withColumn("x", expr)`, `df.withColumns({"x": e1, "y": e2})` |
| rename / drop | `df.withColumnRenamed("a", "b")`, `df.drop("a", "b")` |
| `WHERE` | `df.where((F.col("a") == 1) & (F.col("b") > 2))` (parentheses!) |
| `IN` / `LIKE` / `BETWEEN` | `F.col("a").isin(1, 2)`, `.like("x%")`, `.between(1, 5)` |
| `IS NULL` / `<=>` | `.isNull()`, `.isNotNull()`, `.eqNullSafe(other)` |
| `COALESCE` | `F.coalesce("a", F.lit(0))`, `df.fillna({"a": 0})` |
| `CASE WHEN` | `F.when(cond, v).when(cond2, v2).otherwise(v3)` |
| `CAST` / `TRY_CAST` | `F.col("a").cast("int")`, `F.col("a").try_cast("int")` |
| `DISTINCT` | `df.distinct()`, `df.dropDuplicates(["key"])` (arbitrary row kept) |
| `ORDER BY a DESC NULLS LAST` | `df.orderBy(F.desc_nulls_last("a"))` |
| `LIMIT 10` | `df.limit(10)` |
| `UNION ALL` | `df1.unionByName(df2)` (never plain `union`) |

## Strings and dates
| Task | PySpark |
|---|---|
| trim / lower / upper / initcap | `F.trim`, `F.lower`, `F.upper`, `F.initcap` |
| replace / extract | `F.regexp_replace(c, r"\s+", " ")`, `F.regexp_extract(c, r"@(.+)$", 1)` |
| split, take part | `F.element_at(F.split(c, "@"), 1)` (1-based) |
| concat | `F.concat_ws(" ", "first", "last")` |
| to date / timestamp | `F.to_date(c, "yyyy-MM-dd")`, `F.try_to_timestamp(c, F.lit("yyyy-MM-dd HH:mm"))` |
| truncate | `F.date_trunc("month", ts)` (timestamp), `F.trunc(date, "month")` (date) |
| format / parts | `F.date_format(ts, "yyyy-MM")`, `F.year`, `F.month`, `F.dayofweek`, `F.hour` |
| differences | `F.datediff(end, start)`, `F.months_between`, `F.date_add(d, 7)` |

## Aggregation and joins
| SQL | PySpark |
|---|---|
| `GROUP BY ... HAVING` | `df.groupBy("k").agg(F.sum("x").alias("s")).where("s > 10")` |
| `COUNT(DISTINCT x)` | `F.countDistinct("x")`, `F.approx_count_distinct("x")` |
| conditional count | `F.count_if(cond)`, `F.sum(F.when(cond, 1).otherwise(0))` |
| median / percentile | `F.median("x")`, `F.percentile_approx("x", 0.9)` |
| `ROLLUP` / `CUBE` | `df.rollup("a", "b")`, `df.cube("a", "b")` |
| pivot | `df.groupBy("m").pivot("status", ["a", "b"]).count()` |
| join on same-named key | `a.join(b, "id", "left")` (key appears once) |
| `NOT EXISTS` / `EXISTS` | `a.join(b, "id", "left_anti")` / `"left_semi"` |
| broadcast hint | `a.join(F.broadcast(small), "id")` |

## Windows
```python
w = Window.partitionBy("customer_id").orderBy(F.desc("ts"), "id")      # always a tie-breaker
df.withColumn("rn", F.row_number().over(w)).where("rn = 1").drop("rn")  # latest per key
F.lag("x").over(w), F.lead("x").over(w)                                 # previous / next row
running = Window.partitionBy("k").orderBy("ts").rowsBetween(Window.unboundedPreceding, Window.currentRow)
F.sum("x").over(running)                                                # running total
last7 = Window.orderBy("day_num").rangeBetween(-6, 0)                   # last 7 days (numeric order)
F.sum("x").over(Window.partitionBy("k"))                                # group total on every row
```

## Nested data
| Task | PySpark |
|---|---|
| struct field | `F.col("customer.id")`, `"customer.*"` |
| array to rows | `F.explode("items")`, `F.explode_outer` (keeps empty), `F.posexplode`, `F.inline` |
| work inside an array | `F.expr("transform(items, i -> i.qty * i.price)")`, `F.filter("tags", lambda t: t != "x")` |
| array info | `F.size`, `F.array_contains`, `F.sort_array`, `F.array_distinct` |
| rows to array | `F.collect_list(F.struct("a", "b"))` (sort it), `F.collect_set` |
| JSON string | `F.from_json("body", "a int, b string")`, `F.to_json(F.struct(...))`, `F.get_json_object` |

## Look at a DataFrame
`df.show(20, truncate=False)`, `df.printSchema()`, `df.dtypes`, `df.columns`, `df.explain()`,
`df.count()` (an action: runs a job), `df.limit(5).toPandas()`.

## Engine notes
- ANSI mode is on (Spark 4, Databricks): bad casts raise; use `try_cast`.
- No RDDs or `sparkContext` on serverless / Free Edition / Spark Connect.
- Krishiv (local, fast) runs all of the above except `col[...]`, `getItem` and struct access inside a
  Python lambda; use `element_at` and SQL lambdas in `F.expr`.
