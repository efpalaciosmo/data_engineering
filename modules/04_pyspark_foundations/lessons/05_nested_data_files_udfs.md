# Lesson 5 · Schemas, files, nested JSON and UDFs

<!-- spark -->

**Time:** 2 h · **You will be able to:** read files with an explicit schema, catch corrupt records,
flatten nested JSON into tables, and know when a Python UDF is the wrong tool.

---

## 1. Why this matters

Bronze data arrives as files: JSON from APIs and event hubs, CSV exports, Parquet from other teams.
JSON is nested (objects inside objects, lists of items). The silver layer is flat, typed tables.
Getting from one to the other without losing rows or guessing types is a daily task, and a standard
interview exercise ("here is an order JSON, give me one row per line item").

## 2. The idea

1. **Declare the schema.** Don't let Spark guess.
2. **Keep what doesn't fit.** Malformed rows go to a column or a quarantine, never silently away.
3. **Flatten in steps:** struct fields with `col("a.b")`, arrays with `explode`, then select the final columns.
4. **Prefer built-in functions** to Python UDFs: they run inside the engine, UDFs ship every row to Python.

## 3. Step by step

```python run
import json, tempfile, pathlib
from pyspark.sql import functions as F
from pyspark.sql import types as T

workdir = pathlib.Path(tempfile.mkdtemp())
events = [
    {"order_id": 1, "customer": {"id": 10, "name": "Ana"},
     "items": [{"sku": "A1", "qty": 2, "price": 5.0}, {"sku": "B2", "qty": 1, "price": 20.0}],
     "tags": ["web", "promo"]},
    {"order_id": 2, "customer": {"id": 11, "name": "Luis"}, "items": [], "tags": []},
    {"order_id": 3, "customer": {"id": 12, "name": "Marta"},
     "items": [{"sku": "A1", "qty": 1, "price": 5.0}], "tags": ["store"]},
]
lines = [json.dumps(e) for e in events] + ['{"order_id": "four", "customer": null}', "not json at all"]
(workdir / "orders.json").write_text("\n".join(lines) + "\n")
print((workdir / "orders.json").read_text())
```

<!-- result -->
```text
{"order_id": 1, "customer": {"id": 10, "name": "Ana"}, "items": [{"sku": "A1", "qty": 2, "price": 5.0}, {"sku": "B2", "qty": 1, "price": 20.0}], "tags": ["web", "promo"]}
{"order_id": 2, "customer": {"id": 11, "name": "Luis"}, "items": [], "tags": []}
{"order_id": 3, "customer": {"id": 12, "name": "Marta"}, "items": [{"sku": "A1", "qty": 1, "price": 5.0}], "tags": ["store"]}
{"order_id": "four", "customer": null}
not json at all
```
<!-- /result -->

### 3.1 Read with an explicit schema

```python run
item = T.StructType([
    T.StructField("sku", T.StringType()),
    T.StructField("qty", T.IntegerType()),
    T.StructField("price", T.DoubleType()),
])
schema = T.StructType([
    T.StructField("order_id", T.LongType()),
    T.StructField("customer", T.StructType([
        T.StructField("id", T.LongType()), T.StructField("name", T.StringType())])),
    T.StructField("items", T.ArrayType(item)),
    T.StructField("tags", T.ArrayType(T.StringType())),
    T.StructField("_corrupt_record", T.StringType()),   # where unparsable lines go
])
raw = spark.read.schema(schema).json(str(workdir / "orders.json"))
raw.printSchema()
```

<!-- result -->
```text
root
 |-- order_id: long (nullable = true)
 |-- customer: struct (nullable = true)
 |    |-- id: long (nullable = true)
 |    |-- name: string (nullable = true)
 |-- items: array (nullable = true)
 |    |-- element: struct (containsNull = true)
 |    |    |-- sku: string (nullable = true)
 |    |    |-- qty: integer (nullable = true)
 |    |    |-- price: double (nullable = true)
 |-- tags: array (nullable = true)
 |    |-- element: string (containsNull = true)
 |-- _corrupt_record: string (nullable = true)
```
<!-- /result -->

A DDL string works too and is shorter:
`"order_id long, customer struct<id: long, name: string>, items array<struct<sku: string, qty: int, price: double>>, tags array<string>"`.

Why not `inferSchema`? Inference reads the data an extra time, and guesses from what it sees: a column
that is all integers today becomes `long`, tomorrow one value is `"N/A"` and it becomes `string`, and
every job downstream breaks. In production, the schema is part of the contract with the source.

### 3.2 Corrupt records: see them, don't lose them

```python run
raw.select("order_id", "customer.name", "_corrupt_record").show(truncate=False)
```

<!-- result -->
```text
+--------+-----+--------------------------------------+
|order_id|name |_corrupt_record                       |
+--------+-----+--------------------------------------+
|1       |Ana  |NULL                                  |
|2       |Luis |NULL                                  |
|3       |Marta|NULL                                  |
|NULL    |NULL |{"order_id": "four", "customer": null}|
|NULL    |NULL |not json at all                       |
+--------+-----+--------------------------------------+
```
<!-- /result -->

The JSON reader's `mode` decides what happens to bad lines:

| mode | Bad line | Use when |
|---|---|---|
| `PERMISSIVE` (default) | fields set to NULL, raw text in `_corrupt_record` (if that column is in the schema) | bronze ingestion: keep everything, split later |
| `DROPMALFORMED` | dropped silently | almost never: you lose data without a trace |
| `FAILFAST` | the job fails | a contract that must never break |

Split good and bad rows, like lesson 2 did with casts. One catch: Spark refuses a query that reads
**only** `_corrupt_record` straight from the files (the column is filled while parsing, so a query
that needs no other field would skip the parsing). Materialize the parsed rows first. In a pipeline
you would write the bronze table and read it back; here `cache()` does the job:

```python run
raw = raw.cache()
bad = raw.where(F.col("_corrupt_record").isNotNull())
good = raw.where(F.col("_corrupt_record").isNull()).drop("_corrupt_record")
print("good:", good.count(), " bad:", bad.count())
```

<!-- result -->
```text
good: 3  bad: 2
```
<!-- /result -->

On Databricks, **Auto Loader** does this for you with a `_rescued_data` column and schema evolution
(module 06), and Lakeflow declarative pipelines add expectations (module 09). The idea is the same.

### 3.3 Structs: dot notation

```python run
good.select("order_id", F.col("customer.id").alias("customer_id"), "customer.name").show()
```

<!-- result -->
```text
+--------+-----------+-----+
|order_id|customer_id| name|
+--------+-----------+-----+
|       1|         10|  Ana|
|       2|         11| Luis|
|       3|         12|Marta|
+--------+-----------+-----+
```
<!-- /result -->

`customer.*` expands every field of a struct into columns.

### 3.4 Arrays: explode into rows

```python run
lines_df = (good
    .select("order_id", F.col("customer.id").alias("customer_id"), F.explode("items").alias("item"))
    .select("order_id", "customer_id", "item.sku", "item.qty", "item.price",
            (F.col("item.qty") * F.col("item.price")).alias("line_total")))
lines_df.orderBy("order_id", "sku").show()
```

<!-- result -->
```text
+--------+-----------+---+---+-----+----------+
|order_id|customer_id|sku|qty|price|line_total|
+--------+-----------+---+---+-----+----------+
|       1|         10| A1|  2|  5.0|      10.0|
|       1|         10| B2|  1| 20.0|      20.0|
|       3|         12| A1|  1|  5.0|       5.0|
+--------+-----------+---+---+-----+----------+
```
<!-- /result -->

Order 2 has an empty `items` array and **disappeared**. That is right for a line-item table (no lines,
no rows) and wrong for "every order with its item count". `explode_outer` keeps it with NULLs:

```python run
good.select("order_id", F.explode_outer("items").alias("item")).select("order_id", "item.sku").orderBy("order_id").show()
```

<!-- result -->
```text
+--------+----+
|order_id| sku|
+--------+----+
|       1|  A1|
|       1|  B2|
|       2|NULL|
|       3|  A1|
+--------+----+
```
<!-- /result -->

Other array tools you will use: `F.posexplode` (adds the position), `F.size("items")`,
`F.array_contains("tags", "promo")`, and `F.inline("items")` (explodes an array of structs straight
into columns).

### 3.5 Higher-order functions: work inside an array without exploding

```python run
good.select(
    "order_id",
    F.size("items").alias("n_items"),
    F.expr("transform(items, i -> i.qty * i.price)").alias("line_totals"),
    F.filter("tags", lambda tag: tag != "promo").alias("tags_no_promo"),
    F.array_contains("tags", "promo").alias("is_promo"),
).orderBy("order_id").show(truncate=False)
```

<!-- result -->
```text
+--------+-------+------------+-------------+--------+
|order_id|n_items|line_totals |tags_no_promo|is_promo|
+--------+-------+------------+-------------+--------+
|1       |2      |[10.0, 20.0]|[web]        |true    |
|2       |0      |[]          |[]           |false   |
|3       |1      |[5.0]       |[store]      |false   |
+--------+-------+------------+-------------+--------+
```
<!-- /result -->

`transform`, `filter`, `exists`, `aggregate` run inside the engine on each array. They take a Python
lambda (`F.filter("tags", lambda tag: ...)`) or an SQL lambda inside `F.expr` (`i -> i.qty * i.price`).
Spark accepts `lambda i: i["qty"] * i["price"]` too; Krishiv doesn't read struct fields inside a
Python lambda yet, so the course uses the SQL form there. They avoid an
explode plus a group by (a shuffle) when the result is still one row per order.

### 3.6 Build nested output: struct, collect_list, to_json

The reverse trip, for an API or a document store:

```python run
(lines_df.groupBy("order_id")
 .agg(F.sort_array(F.collect_list(F.struct("sku", "qty"))).alias("items"))
 .select("order_id", F.to_json(F.struct("order_id", "items")).alias("payload"))
 .orderBy("order_id").show(truncate=False))
```

<!-- result -->
```text
+--------+------------------------------------------------------------------+
|order_id|payload                                                           |
+--------+------------------------------------------------------------------+
|1       |{"order_id":1,"items":[{"sku":"A1","qty":2},{"sku":"B2","qty":1}]}|
|3       |{"order_id":3,"items":[{"sku":"A1","qty":1}]}                     |
+--------+------------------------------------------------------------------+
```
<!-- /result -->

`collect_list` order is not guaranteed after a shuffle; sort the array (or sort inside the struct)
when the order matters to a test or a consumer.

### 3.7 JSON stored as a string column

Sources such as Event Hubs and Kafka deliver the payload as a string (or bytes). Parse it with
`from_json` and a schema:

```python run
msgs = spark.createDataFrame(
    [('{"device": "d1", "reading": {"temp": 21.5}}',), ('{"device": "d2", "reading": {"temp": null}}',)],
    "body string")
(msgs.select(F.from_json("body", "device string, reading struct<temp: double>").alias("m"))
 .select("m.device", F.col("m.reading.temp").alias("temp")).show())
```

<!-- result -->
```text
+------+----+
|device|temp|
+------+----+
|    d1|21.5|
|    d2|NULL|
+------+----+
```
<!-- /result -->

`get_json_object(col, "$.reading.temp")` pulls one field without a schema, handy for exploring, but
every value comes back as a string.

### 3.8 Write files

```python run
out = workdir / "order_lines"
lines_df.write.mode("overwrite").parquet(str(out))
print(spark.read.parquet(str(out)).count(), "rows written as Parquet")
```

<!-- result -->
```text
3 rows written as Parquet
```
<!-- /result -->

- **Parquet** is columnar and typed: the default for analytics. **Delta** is Parquet plus a transaction
  log (ACID, MERGE, time travel): the default table format on Databricks and Fabric, module 05.
- `mode`: `overwrite`, `append`, `errorifexists` (the default), `ignore`. On a table that others read,
  a blind `overwrite` is dangerous; module 05 shows `replaceWhere` and `MERGE`.
- `partitionBy("date")` writes one folder per value. Good for big tables filtered by that column,
  bad for high-cardinality columns (millions of tiny files). On Databricks, liquid clustering usually
  replaces it (module 12).
- On Databricks you write tables, not paths: `df.write.saveAsTable("main.silver.order_lines")`.

### 3.9 UDFs: the last resort

```python run
@F.udf("string")
def mask_email(email):
    if email is None:
        return None
    user, _, domain = email.partition("@")
    return user[0] + "***@" + domain

customers = spark.createDataFrame([(1, "ana@mail.com"), (2, None)], "id int, email string")
customers.select("id", mask_email("email").alias("masked")).show()

builtin = F.concat(F.substring("email", 1, 1), F.lit("***@"), F.substring_index("email", "@", -1))
customers.select("id", builtin.alias("masked")).show()
```

<!-- result -->
```text
+---+-------------+
| id|       masked|
+---+-------------+
|  1|a***@mail.com|
|  2|         NULL|
+---+-------------+

+---+-------------+
| id|       masked|
+---+-------------+
|  1|a***@mail.com|
|  2|         NULL|
+---+-------------+
```
<!-- /result -->

Same result. The UDF version sends every row from the engine to a Python process and back
(serialization both ways), and the optimizer can't see inside it. The built-in version runs in the
engine. Rules:

1. Look for a built-in function first (`pyspark.sql.functions` has hundreds), or an SQL expression.
2. If you need Python, use a **pandas UDF** (`@F.pandas_udf`), which moves data in Arrow batches and is
   much faster than a row-by-row UDF.
3. Keep UDFs pure and test them as normal Python functions (module 02, lesson 5).

## 4. Common mistakes

| Mistake | What happens | Do this instead |
|---|---|---|
| `inferSchema` in production | types change when the data changes; jobs break | declare the schema |
| `DROPMALFORMED` | bad rows vanish with no trace | `PERMISSIVE` + `_corrupt_record`, then quarantine |
| `explode` when empty arrays matter | parents with no children disappear | `explode_outer` |
| explode then group by just to sum an array | an unneeded shuffle | `aggregate` / `transform` on the array |
| trusting `collect_list` order | flaky tests and outputs | `sort_array` or sort inside a struct |
| a Python UDF for string work | slow, opaque to the optimizer | built-in functions; pandas UDF if you must |
| `partitionBy` on a high-cardinality column | millions of small files | partition by date, or use clustering |

## 5. Recap

- Schema first; keep corrupt records in a column and route them to quarantine.
- `col("a.b")` for structs, `explode` / `explode_outer` for arrays, higher-order functions to stay in one row.
- Write Parquet or (on the platforms) Delta tables; choose the write mode on purpose.
- Built-in functions beat pandas UDFs, which beat plain Python UDFs.

## 6. Check yourself

1. A JSON source adds a new field `coupon`. Your explicit schema doesn't have it. What happens, and is that good?
2. Flatten `{"id": 1, "items": [{"sku": "a", "qty": 2}]}` to columns `id, sku, qty` in two ways.
3. Why can't Catalyst push a filter through a Python UDF?
4. When is `DROPMALFORMED` acceptable?

<details><summary>Answers</summary>

1. The field is ignored. That is safe (nothing breaks) but you won't notice new data. Auto Loader's
   `_rescued_data` or schema evolution (module 06) catches it; a schema-drift check in tests is another option.
2. `select("id", F.explode("items").alias("i")).select("id", "i.sku", "i.qty")`, or
   `select("id", F.inline("items"))`.
3. The UDF is a black box to the optimizer: it can't know what the function returns, so it can't
   reorder or simplify around it, and it must run it on every row.
4. Exploration or a throwaway analysis where losing a few rows doesn't matter. Not in a pipeline.
</details>

## 7. Practice

Hard: `explode_order_items` and `word_count_df` in `exercises/transformations.py`. Then load
`samples.nyctaxi.trips` or any JSON sample on Databricks Free Edition and write a bronze-to-silver
notebook that declares the schema and counts corrupt rows.
