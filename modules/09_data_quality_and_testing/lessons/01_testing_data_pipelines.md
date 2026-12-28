# Lesson 1 · What can be wrong, and testing transformations

**Time:** 2 h · **You will be able to:** name the dimensions of data quality, check them in SQL, and unit test a transformation.

---

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

## 1. Why this matters

A pipeline that runs green and publishes wrong numbers is worse than one that fails. Tests catch
mistakes in your **code**; data checks catch surprises in the **data**. You need both.

## 2. The idea

| Dimension | Question | Typical check |
|---|---|---|
| completeness | is anything missing? | nulls, missing days, row counts |
| validity | does each value make sense? | ranges, formats, allowed values |
| uniqueness | is each thing there once? | duplicate keys |
| consistency | do tables agree? | orphan keys, totals that match |
| timeliness | is it recent enough? | age of the newest row |
| accuracy | does it match reality? | reconciliation with the source |

```text
          many unit tests (seconds, on your laptop, every commit)
       some integration tests (a whole pipeline on sample data, in CI)
     few end-to-end checks (a staging environment)
   data checks in production, on every run
```

## 3. Step by step

### 3.1 One query per dimension, on the shop data
A check is a query that returns the **offending rows** or their count: zero means healthy.

```sql run
SELECT 'completeness: customers without email' AS check_name,
       count(*) FILTER (WHERE email IS NULL) AS offending FROM customers
UNION ALL
SELECT 'uniqueness: repeated emails',
       count(*) FROM (SELECT lower(email) FROM customers WHERE email IS NOT NULL
                      GROUP BY 1 HAVING count(*) > 1)
UNION ALL
SELECT 'consistency: items without an order',
       count(*) FROM order_items i LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL
UNION ALL
SELECT 'validity: non-positive quantities',
       count(*) FROM order_items WHERE quantity <= 0;
```

<!-- result -->
| check_name | offending |
|---|---|
| completeness: customers without email | 2 |
| uniqueness: repeated emails | 0 |
| consistency: items without an order | 0 |
| validity: non-positive quantities | 0 |

*4 rows*
<!-- /result -->

### 3.2 Beware of NULL in rules
A rule describes a **valid** row. With `NULL`, `amount > 0` is neither true nor false, so
`WHERE NOT (amount > 0)` does not find it.

```sql run
WITH t(amount) AS (VALUES (10), (-1), (NULL))
SELECT count(*) FILTER (WHERE NOT (amount > 0))            AS naive_violations,
       count(*) FILTER (WHERE NOT coalesce(amount > 0, false)) AS violations
FROM t;
```

<!-- result -->
| naive_violations | violations |
|---|---|
| 1 | 2 |

*1 row*
<!-- /result -->

### 3.3 Unit testing a transformation
Keep the logic in functions that take and return DataFrames. Reading and writing stay outside.

```python
# src/orders.py
def net_amounts(items: DataFrame) -> DataFrame:
    return items.withColumn(
        "net", F.round(F.col("quantity") * F.col("unit_price") * (1 - F.coalesce("discount", F.lit(0))), 2))

# tests/test_orders.py
def test_a_missing_discount_counts_as_zero(spark):
    items = spark.createDataFrame([(2, 10.0, None)], "quantity int, unit_price double, discount double")
    assert net_amounts(items).first().net == 20.0
```

A good unit test uses a handful of hand-written rows, one behaviour per test, and includes the ugly
cases: empty input, nulls, duplicates, ties, boundaries of dates and time zones. For comparing whole
DataFrames use `chispa` (`assert_df_equality`), which shows the differing rows.

### 3.4 What not to test
Do not test that Spark can filter. Test **your** rules: the discount logic, the deduplication order,
what happens to a row with no customer.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| logic inside notebook cells | move it to functions in a module, import it |
| testing against production data | tiny explicit inputs: the expected result must be obvious |
| asserting only row counts | assert values |
| depending on row order | sort, or compare as sets |
| `current_date()` inside the function | pass the date as an argument |

## 5. Recap
- Six dimensions; each check is a query that returns what is wrong.
- Treat `NULL` explicitly in every rule.
- Pure DataFrame functions are testable; test behaviour, including the edges.

## 6. Check yourself
1. Why did `WHERE NOT (amount > 0)` miss a row?
2. Which dimension is "yesterday's partition is absent"?
3. What makes a function hard to unit test?

<details><summary>Answers</summary>

1. The comparison with `NULL` is unknown, and `NOT unknown` is unknown, which `WHERE` drops.
2. Completeness (and timeliness).
3. Reading or writing tables inside it, global state, the current time, randomness.
</details>

## 7. Practice
Add three tests to your module 04 solutions for edge cases the given tests do not cover.
