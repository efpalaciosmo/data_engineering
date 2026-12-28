# Lesson 2 · Summarising: GROUP BY, aggregate functions and HAVING

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1 h · **You will be able to:** compute totals per group, count correctly in the presence of
NULLs and duplicates, and filter groups.

---

## 1. Why this matters

Almost every report, KPI and gold table is an aggregation: revenue per day, orders per customer,
error rate per source. The two classic bugs are counting the wrong thing (`COUNT(*)` vs
`COUNT(col)`) and summing at the wrong grain (lesson 3 shows that one).

## 2. The idea

`GROUP BY` splits the rows into buckets that share the same values in the grouping columns, then each
aggregate function squashes one bucket into one value. **The result has one row per group.**

That gives you the one rule to remember: every column in `SELECT` must either be in `GROUP BY` or be
inside an aggregate. Otherwise the database would not know which of the many values in the bucket
to show.

## 3. Step by step

### 3.1 Aggregates over the whole table

Without `GROUP BY`, the whole table is one group:

```sql run
SELECT count(*)                 AS customers,
       count(email)             AS with_email,      -- COUNT(col) skips NULLs
       count(DISTINCT country)  AS countries,
       min(signup_date)         AS first_signup,
       max(signup_date)         AS last_signup
FROM customers;
```

<!-- result -->
| customers | with_email | countries | first_signup | last_signup |
|---|---|---|---|---|
| 10 | 8 | 4 | 2024-01-05 | 2024-05-02 |

*1 row*
<!-- /result -->

`count(*)` counts rows. `count(email)` counts rows where `email` is not NULL. That difference
(10 vs 8) is how you measure completeness of a column in a data quality check.

### 3.2 One row per group

```sql run
SELECT country,
       count(*) AS customers
FROM customers
GROUP BY country
ORDER BY customers DESC, country;
```

<!-- result -->
| country | customers |
|---|---|
| CO | 4 |
| US | 3 |
| MX | 2 |
| CA | 1 |

*4 rows*
<!-- /result -->

### 3.3 Group by more than one column, and by expressions

Revenue of an order line is `quantity * unit_price * (1 - discount)`. Let's compute revenue per month
and status. `date_trunc('month', ts)` rounds a timestamp down to the first day of its month.

```sql run
SELECT date_trunc('month', o.order_ts)::DATE                    AS month,
       o.status,
       count(DISTINCT o.order_id)                               AS orders,
       sum(i.quantity * i.unit_price * (1 - i.discount))        AS revenue
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
GROUP BY 1, 2                       -- 1 and 2 mean "first and second SELECT expression"
ORDER BY month, status;
```

<!-- result -->
| month | status | orders | revenue |
|---|---|---|---|
| 2024-01-01 | cancelled | 1 | 400.00 |
| 2024-01-01 | completed | 2 | 980.00 |
| 2024-02-01 | completed | 3 | 970.00 |
| 2024-03-01 | completed | 4 | 1610.00 |
| 2024-03-01 | returned | 1 | 80.00 |
| 2024-04-01 | cancelled | 1 | 40.00 |
| 2024-04-01 | completed | 3 | 1290.00 |
| 2024-05-01 | completed | 3 | 600.00 |

*8 rows*
<!-- /result -->

`count(DISTINCT o.order_id)` is needed because after the join there is one row per **order line**,
not per order. `count(*)` would count lines.

### 3.4 Filter groups with HAVING

`WHERE` runs before grouping and filters rows. `HAVING` runs after grouping and filters groups, so it
can use aggregates.

```sql run
SELECT customer_id,
       count(*)          AS completed_orders
FROM orders
WHERE status = 'completed'          -- row filter: only completed orders are counted
GROUP BY customer_id
HAVING count(*) >= 2                -- group filter: only customers with 2+ such orders
ORDER BY completed_orders DESC, customer_id;
```

<!-- result -->
| customer_id | completed_orders |
|---|---|
| 1 | 4 |
| 2 | 2 |
| 4 | 2 |
| 7 | 2 |

*4 rows*
<!-- /result -->

Put a condition in `WHERE` whenever it doesn't need an aggregate: it removes rows early, which is
faster and clearer.

### 3.5 Conditional aggregation (one pass, many metrics)

Put a condition inside the aggregate to compute several metrics in one scan. This is also how you
pivot rows into columns.

```sql run
SELECT customer_id,
       count(*)                                         AS all_orders,
       count(*) FILTER (WHERE status = 'completed')     AS completed,
       sum(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled   -- portable version
FROM orders
GROUP BY customer_id
ORDER BY customer_id;
```

<!-- result -->
| customer_id | all_orders | completed | cancelled |
|---|---|---|---|
| 1 | 4 | 4 | 0 |
| 2 | 3 | 2 | 1 |
| 3 | 1 | 1 | 0 |
| 4 | 3 | 2 | 0 |
| 5 | 1 | 1 | 0 |
| 6 | 2 | 1 | 1 |
| 7 | 2 | 2 | 0 |
| 8 | 1 | 1 | 0 |
| 9 | 1 | 1 | 0 |

*9 rows*
<!-- /result -->

`FILTER (WHERE …)` works in DuckDB, PostgreSQL and Spark SQL. The `SUM(CASE …)` form works everywhere,
including T-SQL in the Fabric Warehouse.

### 3.6 Aggregates and NULL

All aggregates except `count(*)` ignore NULLs. That makes `avg(x)` equal to `sum(x) / count(x)`,
**not** `sum(x) / count(*)`:

```sql run
SELECT avg(score)                     AS avg_ignores_nulls,
       sum(score) / count(*)          AS avg_treating_null_as_zero,
       sum(score)                     AS total
FROM (VALUES (10), (20), (NULL)) AS t(score);
```

<!-- result -->
| avg_ignores_nulls | avg_treating_null_as_zero | total |
|---|---|---|
| 15.0 | 10.0 | 30 |

*1 row*
<!-- /result -->

Neither is "right": decide whether a missing value means "unknown" (ignore it) or "zero" (then write
`avg(coalesce(score, 0))`). Also note that `sum` over an empty set or only NULLs is NULL, not 0.

### 3.7 Useful aggregate functions

| Function | Gives you |
|---|---|
| `count(*)`, `count(col)`, `count(DISTINCT col)` | rows, non-null values, distinct non-null values |
| `sum`, `avg`, `min`, `max` | the usual |
| `string_agg(col, ', ' ORDER BY col)` | list of values as text (`collect_list`/`array_join` in Spark, `STRING_AGG` in T-SQL) |
| `median(col)`, `quantile_cont(col, 0.9)` | percentiles (DuckDB); `percentile_approx` in Spark |
| `any_value(col)` | any value from the group, for columns you know are constant |
| `bool_or(cond)`, `bool_and(cond)` | did any / all rows match? |

```sql run
SELECT category,
       count(*)                                   AS products,
       string_agg(name, ', ' ORDER BY name)       AS names,
       bool_or(NOT is_active)                     AS has_inactive
FROM products
GROUP BY category
ORDER BY category;
```

<!-- result -->
| category | products | names | has_inactive |
|---|---|---|---|
| Electronics | 4 | Headphones, Laptop 14, Monitor 27, USB-C Cable | False |
| Furniture | 2 | Desk Chair, Standing Desk | False |
| Grocery | 2 | Coffee Beans 1kg, Green Tea | True |

*3 rows*
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| column in `SELECT` not in `GROUP BY` | error (or random value in MySQL) | group by it or aggregate it |
| `count(*)` after a join to lines | counts lines, not orders | `count(DISTINCT order_id)` |
| aggregate in `WHERE` | error | move it to `HAVING` |
| non-aggregate filter in `HAVING` | works but slower and confusing | move it to `WHERE` |
| `avg` on a column with NULLs | NULLs silently ignored | decide; `coalesce` if NULL means 0 |
| `sum` of nothing | NULL, breaks later arithmetic | `coalesce(sum(x), 0)` |

## 5. Recap

- One row per group; every selected column is grouped or aggregated.
- `count(*)` counts rows, `count(col)` counts non-NULL values.
- `WHERE` filters rows before grouping, `HAVING` filters groups after.
- Conditional aggregation (`FILTER` or `SUM(CASE…)`) computes many metrics in one pass and pivots.

## 6. Check yourself

1. What does `SELECT country, city, count(*) FROM customers GROUP BY country` do?
2. Which is faster and why: `WHERE status = 'completed'` or `HAVING status = 'completed'` (with `status` in the GROUP BY)?
3. How many rows does `SELECT count(email) FROM customers WHERE email IS NULL` return, and what value?

<details><summary>Answers</summary>

1. It fails: `city` is neither grouped nor aggregated.
2. `WHERE`: it discards rows before they are grouped, so less work happens. The result is the same.
3. One row with the value **0**. The `WHERE` keeps the 2 rows with a NULL email, and `count(email)`
   skips NULLs. An aggregate without `GROUP BY` always returns exactly one row.
</details>

## 7. Practice

`exercises/easy/e04_count_variants.sql`, `e05_countries_having.sql`, `e06_revenue_by_category.sql`,
`e10_orders_by_month_status.sql`,
`exercises/medium/m10_pivot_store_status.sql`.
