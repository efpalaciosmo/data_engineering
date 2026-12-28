# Lesson 2 · Contracts, expectations and quarantine

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** decide what happens to a bad row, enforce rules in Delta and in Lakeflow pipelines, and publish only data that passed.

---

## 1. Why this matters

Finding bad data is easy. The design question is what the pipeline does next, at three in the
morning, without you.

## 2. The idea

| Action | Bad row | Use when |
|---|---|---|
| warn | kept, counted | you are still learning the data |
| quarantine | set aside with the reason | rows can be fixed and replayed (the usual choice) |
| drop | removed, counted | the row is useless |
| fail | the whole load stops | publishing would be worse than publishing nothing |

A **data contract** is the agreement with the producer: schema, keys, allowed values, delivery time,
and what happens when it is broken. Check it at the boundary, where data enters a layer.

## 3. Step by step

### 3.1 The table refuses

```python run
import tempfile
from pyspark.sql import functions as F

path = f"{tempfile.mkdtemp()}/payments"
spark.createDataFrame([(1, 10.0, "COP")], "id int, amount double, currency string") \
     .write.format("delta").save(path)
spark.sql(f"ALTER TABLE delta.`{path}` ADD CONSTRAINT positive_amount CHECK (amount > 0)")

batch = spark.createDataFrame([(2, 5.0, "USD"), (3, -1.0, "COP")], "id int, amount double, currency string")
try:
    batch.write.format("delta").mode("append").save(path)
except Exception as e:
    print("write rejected:", "CHECK constraint" in str(e) or "DELTA_VIOLATE_CONSTRAINT" in str(e))
print("rows in table:", spark.read.format("delta").load(path).count())
```

<!-- result -->
```text
write rejected: True
rows in table: 1
```
<!-- /result -->

`CHECK` and `NOT NULL` are enforced, all or nothing: the good row 2 was not written either. (Primary
and foreign keys in Unity Catalog are **informational**: nothing enforces them.)

### 3.2 Write, audit, publish
Load into a staging table, run the checks, and only then move the data where readers see it.

```python run
staging = batch.withColumn("ok", F.coalesce(F.col("amount") > 0, F.lit(False)))
summary = staging.agg(F.count("*").alias("rows"),
                      F.sum((~F.col("ok")).cast("int")).alias("bad")).first()
bad_share = summary.bad / summary.rows
print(f"rows={summary.rows} bad={summary.bad} share={bad_share:.0%}")
print("publish" if bad_share <= 0.01 else "stop: keep the previous version and alert")
```

<!-- result -->
```text
rows=2 bad=1 share=50%
stop: keep the previous version and alert
```
<!-- /result -->

A threshold makes sense of both extremes: one bad row in a million should not stop the business; half
the file being bad means the file is wrong.

### 3.3 Expectations in a Lakeflow pipeline
```python
from pyspark import pipelines as dp

@dp.table
@dp.expect("has_city", "city IS NOT NULL")                      # warn
@dp.expect_or_drop("valid_amount", "amount > 0")                # drop
@dp.expect_or_fail("has_key", "order_id IS NOT NULL")           # stop the update
def orders_silver():
    return spark.readStream.table("orders_bronze")
```
In SQL: `CONSTRAINT valid_amount EXPECT (amount > 0) ON VIOLATION DROP ROW`. Counts per expectation
are recorded in the pipeline event log. There is no built-in quarantine action: define a second table
that selects the rows matching the negation of the rules.

### 3.4 Where each tool applies
| Tool | Where | Strength |
|---|---|---|
| explicit schema, rescued data | ingestion | shape |
| expectations | Lakeflow pipelines | per-row rules with metrics |
| constraints | Delta tables | last line of defence for every writer |
| queries in a job task | any platform | cross-table and aggregate rules |
| Great Expectations, Soda, dbt tests | any platform | a shared catalogue of checks |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| filtering bad rows with no trace | quarantine with the rule names and the load date |
| fail on every rule | the pipeline is always red and people stop looking |
| warn on every rule | nobody reads the metrics |
| a quarantine nobody empties | give it an owner and an alert on growth |
| checking only after publishing | audit before readers can see it |

## 5. Recap
- Choose warn, quarantine, drop or fail per rule, by consequence.
- Constraints protect tables; expectations measure pipelines; write-audit-publish protects readers.

## 6. Check yourself
1. Why was the valid row also rejected in 3.1?
2. Which action fits "negative stock quantity" in a nightly report?
3. Are primary keys enforced in Unity Catalog?

<details><summary>Answers</summary>

1. A Delta write is one transaction.
2. Usually quarantine: the report goes out, and someone investigates the rows.
3. No, they document and can inform the optimizer.
</details>

## 7. Practice
`check_expectations`, `split_valid_quarantine` and `assert_schema` in
[the exercises](../exercises/quality.py).
