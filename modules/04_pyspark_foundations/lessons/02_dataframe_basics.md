# Lesson 2 · DataFrame basics: columns, types, NULLs and cleaning

<!-- spark -->

**Time:** 2 h · **You will be able to:** translate any `SELECT ... WHERE ...` you know from module 01
into PySpark, cast and clean text without crashing on bad values, and handle NULLs on purpose.

---

## 1. Why this matters

Most PySpark at work is not clever: it is selecting, renaming, casting and cleaning columns so the
next layer can trust them (bronze to silver). Interviewers test whether you can do it fluently,
without looking up every function, and whether bad input crashes your job or ends up somewhere you
can see it.

## 2. The idea: a DataFrame is a SQL query you build in Python

Everything in this lesson has a SQL twin. You already know the SQL; this lesson is the vocabulary.

| SQL | PySpark |
|---|---|
| `SELECT a, b AS c` | `df.select("a", F.col("b").alias("c"))` |
| `SELECT *, x + 1 AS y` | `df.withColumn("y", F.col("x") + 1)` |
| `WHERE a = 1 AND b IS NULL` | `df.where((F.col("a") == 1) & F.col("b").isNull())` |
| `CASE WHEN ... THEN ... ELSE ... END` | `F.when(cond, v).when(...).otherwise(v)` |
| `COALESCE(a, 'x')` | `F.coalesce("a", F.lit("x"))` |
| `CAST(a AS INT)` / `TRY_CAST` | `F.col("a").cast("int")` / `F.col("a").try_cast("int")` |
| `ORDER BY a DESC, b` | `df.orderBy(F.desc("a"), "b")` |

And you can always drop into SQL: `spark.sql("SELECT ...")` on a temp view, or `F.expr("...")` for
one expression. The optimizer doesn't care which you write.

## 3. Step by step

Setup (on Databricks you would read tables with `spark.table("catalog.schema.customers")`):

```python run
from pyspark.sql import functions as F
from de_course.datasets import retail

t = retail(spark)
customers, orders, refunds = t["customers"], t["orders"], t["raw_refunds"]
customers.show()
```

<!-- result -->
```text
+-----------+--------------+---------------+-------+---------+-----------+
|customer_id|          name|          email|country|     city|signup_date|
+-----------+--------------+---------------+-------+---------+-----------+
|          1|     Ana Gomez|   ana@mail.com|     CO|   Bogota| 2024-01-05|
|          2|    Luis Perez|   luis@corp.co|     CO| Medellin| 2024-01-20|
|          3|    Marta Diaz|           NULL|     CO|     Cali| 2024-02-02|
|          4|    John Smith|  john@mail.com|     US|   Austin| 2024-02-14|
|          5|      Sara Lee|   sara@corp.co|     US|     NULL| 2024-03-01|
|          6|    Pedro Ruiz| pedro@mail.com|     MX|Monterrey| 2024-03-10|
|          7|  Elena Torres| elena@mail.com|     MX|     CDMX| 2024-03-15|
|          8| camila  rojas|CAMILA@Mail.com|     CO|   Bogota| 2024-04-01|
|          9|     Tom Brown|           NULL|     US|   Denver| 2024-04-20|
|         10|    Nadia Khan|  nadia@corp.co|     CA|  Toronto| 2024-05-02|
+-----------+--------------+---------------+-------+---------+-----------+
```
<!-- /result -->

### 3.1 Columns: three ways to name one

`"name"`, `F.col("name")` and `customers.name` all refer to a column. Use strings where a function
accepts them, and `F.col` when you need to call a method on the column (`.alias`, `.cast`,
`.isNull`). Avoid `customers.name`: it breaks when you rename the DataFrame variable and when two
DataFrames are joined.

```python run
customers.select(
    "customer_id",
    F.col("name").alias("full_name"),
    F.upper("country").alias("country"),
    (F.col("customer_id") * 100).alias("times_100"),
).show(3)
```

<!-- result -->
```text
+-----------+----------+-------+---------+
|customer_id| full_name|country|times_100|
+-----------+----------+-------+---------+
|          1| Ana Gomez|     CO|      100|
|          2|Luis Perez|     CO|      200|
|          3|Marta Diaz|     CO|      300|
+-----------+----------+-------+---------+
only showing top 3 rows
```
<!-- /result -->

`withColumn` adds or replaces one column and keeps the rest. Several at once: `withColumns({...})`.
Rename with `withColumnRenamed`, remove with `drop`.

```python run
(customers
 .withColumns({"country_lower": F.lower("country"), "signup_year": F.year("signup_date")})
 .withColumnRenamed("name", "full_name")
 .drop("email", "city")
 .show(3))
```

<!-- result -->
```text
+-----------+----------+-------+-----------+-------------+-----------+
|customer_id| full_name|country|signup_date|country_lower|signup_year|
+-----------+----------+-------+-----------+-------------+-----------+
|          1| Ana Gomez|     CO| 2024-01-05|           co|       2024|
|          2|Luis Perez|     CO| 2024-01-20|           co|       2024|
|          3|Marta Diaz|     CO| 2024-02-02|           co|       2024|
+-----------+----------+-------+-----------+-------------+-----------+
only showing top 3 rows
```
<!-- /result -->

> **Performance note.** Each `withColumn` adds a step to the plan. Ten in a loop is fine; hundreds in a
> loop make the plan huge and slow to analyze. Build one `select` (or `withColumns`) instead.

### 3.2 Filtering, and the parentheses trap

Combine conditions with `&` (and), `|` (or), `~` (not), and wrap **each** condition in parentheses,
because Python's `&` binds tighter than `==`:

```python run
recent_done = orders.where(
    (F.col("status") == "completed") & (F.col("order_ts") >= F.lit("2024-05-01").cast("timestamp"))
)
recent_done.show()
orders.where(F.col("status").isin("cancelled", "returned")).select("order_id", "status").show()
```

<!-- result -->
```text
+--------+-----------+--------+-------------------+---------+
|order_id|customer_id|store_id|           order_ts|   status|
+--------+-----------+--------+-------------------+---------+
|     116|          1|       2|2024-05-03 09:00:00|completed|
|     117|          9|       3|2024-05-04 15:35:00|completed|
|     118|          7|       1|2024-05-20 11:11:00|completed|
+--------+-----------+--------+-------------------+---------+

+--------+---------+
|order_id|   status|
+--------+---------+
|     103|cancelled|
|     107| returned|
|     115|cancelled|
+--------+---------+
```
<!-- /result -->

Without the parentheses, `F.col("status") == "completed" & F.col(...)` raises an error or, worse,
compares to something you didn't mean. A string condition also works and is often easier to read:
`orders.where("status = 'completed' AND order_ts >= '2024-05-01'")`.

### 3.3 NULLs: the same three-valued logic as SQL

Comparisons with NULL are NULL, and `where` drops NULL rows. So `email != 'x'` silently drops the
customers with no email:

```python run
print("all customers:            ", customers.count())
print("email != 'ana@mail.com':  ", customers.where(F.col("email") != "ana@mail.com").count())
print("...or email is NULL:      ", customers.where((F.col("email") != "ana@mail.com") | F.col("email").isNull()).count())
```

<!-- result -->
```text
all customers:             10
email != 'ana@mail.com':   7
...or email is NULL:       9
```
<!-- /result -->

The tools:

| Need | Use |
|---|---|
| test for NULL | `F.col("x").isNull()`, `.isNotNull()` (never `== None`) |
| NULL-safe equality | `F.col("a").eqNullSafe(F.col("b"))` (SQL `<=>` / `IS NOT DISTINCT FROM`) |
| default value | `F.coalesce("x", F.lit("unknown"))` |
| fill many columns | `df.fillna({"email": "unknown", "city": "n/a"})` |
| drop incomplete rows | `df.dropna(subset=["email"])` |

```python run
customers.select(
    "customer_id",
    F.coalesce("email", F.lit("unknown")).alias("email"),
    F.col("email").isNotNull().alias("has_email"),
).where(F.col("customer_id").isin(2, 3, 9)).show()
```

<!-- result -->
```text
+-----------+------------+---------+
|customer_id|       email|has_email|
+-----------+------------+---------+
|          2|luis@corp.co|     true|
|          3|     unknown|    false|
|          9|     unknown|    false|
+-----------+------------+---------+
```
<!-- /result -->

### 3.4 CASE WHEN: `when` / `otherwise`

```python run
band = (F.when(F.col("unit_price") < 50, "budget")
         .when(F.col("unit_price") < 300, "mid")
         .otherwise("premium"))
t["products"].select("name", "unit_price", band.alias("band")).orderBy("unit_price").show()
```

<!-- result -->
```text
+----------------+----------+-------+
|            name|unit_price|   band|
+----------------+----------+-------+
|       Green Tea|      8.00| budget|
|     USB-C Cable|     10.00| budget|
|Coffee Beans 1kg|     20.00| budget|
|      Headphones|     80.00|    mid|
|      Desk Chair|    150.00|    mid|
|      Monitor 27|    300.00|premium|
|   Standing Desk|    400.00|premium|
|       Laptop 14|    900.00|premium|
+----------------+----------+-------+
```
<!-- /result -->

Conditions are checked in order, like SQL. Without `otherwise`, rows that match nothing get NULL.

### 3.5 Casting with ANSI mode on

Spark 4 and Databricks run in **ANSI mode**: a cast that can't succeed raises an error instead of
quietly returning NULL. That is good: a silent NULL is a wrong number nobody notices. But raw files
do contain junk, and one bad row should not kill a nightly job.

```python run
refunds.show()
try:
    refunds.select(F.col("amount_text").cast("double")).collect()
except Exception as e:
    print(type(e).__name__, str(e).split("]")[0] + "]")
```

<!-- result -->
```text
+---------+--------+-----------+-----------+
|refund_id|order_id|amount_text|refunded_on|
+---------+--------+-----------+-----------+
|        1|     107|      80.00| 2024-03-10|
|        2|     112|         75| 2024-04-09|
|        3|     113|        N/A| 2024-04-12|
|        4|     116|      1,000| 2024-05-10|
|        5|     118|     30.50 | 2024-05-25|
|        6|     999|      12.00|  yesterday|
|        7|     998|      20.00| 2024-05-28|
+---------+--------+-----------+-----------+

NumberFormatException [CAST_INVALID_INPUT]
```
<!-- /result -->

The rule: **cast with `try_cast` where junk is expected, then decide what to do with the NULLs.**
Clean the text first (trim, remove thousands separators) so only real junk fails:

```python run
amount = F.regexp_replace(F.trim("amount_text"), ",", "")
parsed = refunds.select(
    "refund_id",
    "amount_text",
    amount.try_cast("double").alias("amount"),
    F.col("refunded_on").try_cast("date").alias("refunded_on"),
)
parsed.show()
```

<!-- result -->
```text
+---------+-----------+------+-----------+
|refund_id|amount_text|amount|refunded_on|
+---------+-----------+------+-----------+
|        1|      80.00|  80.0| 2024-03-10|
|        2|         75|  75.0| 2024-04-09|
|        3|        N/A|  NULL| 2024-04-12|
|        4|      1,000|1000.0| 2024-05-10|
|        5|     30.50 |  30.5| 2024-05-25|
|        6|      12.00|  12.0|       NULL|
|        7|      20.00|  20.0| 2024-05-28|
+---------+-----------+------+-----------+
```
<!-- /result -->

Now a bronze-to-silver step splits good rows from bad ones instead of dropping them silently:

```python run
is_bad = F.col("amount").isNull() | F.col("refunded_on").isNull()
good, quarantine = parsed.where(~is_bad), parsed.where(is_bad)
print("good:", good.count(), " quarantine:", quarantine.count())
quarantine.show()
```

<!-- result -->
```text
good: 5  quarantine: 2
+---------+-----------+------+-----------+
|refund_id|amount_text|amount|refunded_on|
+---------+-----------+------+-----------+
|        3|        N/A|  NULL| 2024-04-12|
|        6|      12.00|  12.0|       NULL|
+---------+-----------+------+-----------+
```
<!-- /result -->

Other `try_` functions: `F.try_to_timestamp(col, F.lit("yyyy-MM-dd HH:mm"))`, `F.try_divide`,
`F.try_add`. For decimals use `cast("decimal(10,2)")`; `double` is fine for these lessons, but money in
a warehouse should be `decimal` (module 02, lesson 3 explains why).

### 3.6 Strings

```python run
customers.select(
    "name",
    F.initcap(F.trim(F.regexp_replace("name", r"\s+", " "))).alias("clean_name"),
    F.lower(F.trim("email")).alias("email"),
    F.regexp_extract("email", r"@(.+)$", 1).alias("domain"),
    F.element_at(F.split("email", "@"), 1).alias("user"),
).where(F.col("customer_id").isin(1, 8)).show()
```

<!-- result -->
```text
+--------------+------------+---------------+--------+------+
|          name|  clean_name|          email|  domain|  user|
+--------------+------------+---------------+--------+------+
|     Ana Gomez|   Ana Gomez|   ana@mail.com|mail.com|   ana|
| camila  rojas|Camila Rojas|camila@mail.com|Mail.com|CAMILA|
+--------------+------------+---------------+--------+------+
```
<!-- /result -->

Look at `domain` for customer 8: it says `Mail.com` because it was extracted from the raw email.
Clean a column first, then derive from the clean value. `element_at` is 1-based. You will also see `F.split(...)[0]` and `getItem(0)` (0-based) in other
code; they work on Spark and Databricks, but Krishiv doesn't support that syntax yet, so the course
uses `element_at`.

### 3.7 Dates and timestamps

```python run
orders.select(
    "order_ts",
    F.to_date("order_ts").alias("day"),
    F.date_trunc("month", "order_ts").alias("month_ts"),
    F.trunc(F.to_date("order_ts"), "month").alias("month"),
    F.date_format("order_ts", "yyyy-MM").alias("ym"),
    F.datediff(F.lit("2024-06-01").cast("date"), F.to_date("order_ts")).alias("days_ago"),
).limit(3).show()
```

<!-- result -->
```text
+-------------------+----------+-------------------+----------+-------+--------+
|           order_ts|       day|           month_ts|     month|     ym|days_ago|
+-------------------+----------+-------------------+----------+-------+--------+
|2024-01-10 09:15:00|2024-01-10|2024-01-01 00:00:00|2024-01-01|2024-01|     143|
|2024-01-25 18:40:00|2024-01-25|2024-01-01 00:00:00|2024-01-01|2024-01|     128|
|2024-01-28 11:05:00|2024-01-28|2024-01-01 00:00:00|2024-01-01|2024-01|     125|
+-------------------+----------+-------------------+----------+-------+--------+
```
<!-- /result -->

- `date_trunc` returns a timestamp; `trunc` takes a date and returns a date. Pick what the target column needs.
- Format patterns use Java style: `yyyy-MM-dd HH:mm:ss`. `MM` is month, `mm` is minutes.
- The session time zone (`spark.sql.session.timeZone`) decides how timestamps print. The course
  uses UTC; set it explicitly in jobs so results don't depend on the machine.

### 3.8 Mixing in SQL

```python run
spark.sql("""
    SELECT country, count(*) AS n_customers
    FROM customers
    GROUP BY country
    ORDER BY n_customers DESC, country
""").show()
customers.selectExpr("customer_id", "upper(country) AS country").limit(2).show()
```

<!-- result -->
```text
+-------+-----------+
|country|n_customers|
+-------+-----------+
|     CO|          4|
|     US|          3|
|     MX|          2|
|     CA|          1|
+-------+-----------+

+-----------+-------+
|customer_id|country|
+-----------+-------+
|          1|     CO|
|          2|     CO|
+-----------+-------+
```
<!-- /result -->

Teams often write transformations in SQL and orchestration in Python; on Databricks SQL and Python
cells can sit in the same notebook. Pick what the team reads best, and stay consistent.

## 4. Common mistakes

| Mistake | What happens | Do this instead |
|---|---|---|
| `F.col("a") == 1 & F.col("b") == 2` | error or wrong logic (`&` binds first) | `(F.col("a") == 1) & (F.col("b") == 2)` |
| `F.col("x") == None` | always NULL, filter keeps nothing | `F.col("x").isNull()` |
| `cast` on raw text | job fails on the first bad row (ANSI) | clean, then `try_cast`, then quarantine NULLs |
| `!=` on a nullable column | NULL rows silently dropped | add `| F.col(x).isNull()` or use `eqNullSafe` |
| `withColumn` in a loop over 300 columns | huge plan, slow driver | one `select` with a list comprehension |
| `mm` for months in a format | minutes instead of months | `MM` = month, `mm` = minute |
| Python `if` on a column (`if F.col("x") > 1:`) | error: a column is not a boolean | `F.when(...)` |

## 5. Recap

- `select` picks and computes columns; `withColumn(s)` adds; `where` filters; `orderBy` sorts.
- Wrap each condition in parentheses; use `isNull`, never `== None`.
- ANSI mode makes bad casts fail. Clean text, `try_cast`, and send failed rows to a quarantine table.
- Every PySpark expression has a SQL twin, and `spark.sql` / `F.expr` are always available.

## 6. Check yourself

1. Write the PySpark for: customers from 'CO' or 'US' who have an email, columns `customer_id` and `email` lower-cased.
2. Why does `customers.where(F.col("city") != "Bogota").count()` not count customer 5?
3. A source sends `"1.234,50"` (European format). How do you turn it into `1234.5` without crashing on `"N/A"`?
4. What does `F.when(F.col("x") > 0, "pos")` return for `x = -1`?

<details><summary>Answers</summary>

1. `customers.where(F.col("country").isin("CO", "US") & F.col("email").isNotNull()).select("customer_id", F.lower("email").alias("email"))`
2. Customer 5 has a NULL city; `NULL != 'Bogota'` is NULL and `where` drops it.
3. `F.regexp_replace(F.regexp_replace(F.trim("v"), r"\.", ""), ",", ".").try_cast("double")`:
   remove the thousands dots, turn the decimal comma into a dot, then `try_cast` gives NULL for junk.
4. NULL, because there is no `otherwise`.
</details>

## 7. Practice

`exercises/easy.py`: `colombian_customers`, `recent_completed_orders`, `line_totals`, `email_status`,
`price_bands`, `clean_refunds`. Hard: `clean_orders` in `exercises/transformations.py`.
