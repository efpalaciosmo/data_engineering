# Lesson 5 · Window functions I: ranking, top-N and deduplication

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1.5 h · **You will be able to:** number rows within groups, pick the top N per group with
ties handled on purpose, and keep the latest version of each record, which is the most common
transformation in data engineering.

---

## 1. Why this matters

Sources send the same entity many times: CDC streams, daily full extracts, retries. Silver tables
must hold one row per key. "Keep the latest row per key" is a window function, and interviewers ask
it in almost every data engineering loop.

## 2. The idea

`GROUP BY` collapses each group into one row. A **window function** computes a value for each row
using the other rows of its group, and **keeps every row**.

```text
function(...) OVER (
  PARTITION BY  columns      -- which rows form this row's window (like GROUP BY, but nothing collapses)
  ORDER BY      columns      -- order inside the window (needed for ranking and running totals)
)
```

## 3. Step by step

### 3.1 Compare with GROUP BY

```sql run
-- GROUP BY: one row per category
SELECT category, max(unit_price) AS max_price
FROM products GROUP BY category ORDER BY category;
```

<!-- result -->
| category | max_price |
|---|---|
| Electronics | 900.00 |
| Furniture | 400.00 |
| Grocery | 20.00 |

*3 rows*
<!-- /result -->

```sql run
-- Window: every product keeps its row, and also sees its category's max
SELECT category, name, unit_price,
       max(unit_price) OVER (PARTITION BY category) AS category_max
FROM products
ORDER BY category, unit_price DESC;
```

<!-- result -->
| category | name | unit_price | category_max |
|---|---|---|---|
| Electronics | Laptop 14 | 900.00 | 900.00 |
| Electronics | Monitor 27 | 300.00 | 900.00 |
| Electronics | Headphones | 80.00 | 900.00 |
| Electronics | USB-C Cable | 10.00 | 900.00 |
| Furniture | Standing Desk | 400.00 | 400.00 |
| Furniture | Desk Chair | 150.00 | 400.00 |
| Grocery | Coffee Beans 1kg | 20.00 | 20.00 |
| Grocery | Green Tea | 8.00 | 20.00 |

*8 rows*
<!-- /result -->

### 3.2 ROW_NUMBER, RANK and DENSE_RANK

They differ only in how they treat ties. First, product revenue ranked inside each category:

```sql run
WITH product_revenue AS (
  SELECT p.category, p.name,
         sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM products p
  JOIN order_items i USING (product_id)
  JOIN orders o USING (order_id)
  WHERE o.status = 'completed'
  GROUP BY p.category, p.name
)
SELECT category, name, revenue,
       row_number() OVER (PARTITION BY category ORDER BY revenue DESC) AS row_number,
       rank()       OVER (PARTITION BY category ORDER BY revenue DESC) AS rank,
       dense_rank() OVER (PARTITION BY category ORDER BY revenue DESC) AS dense_rank
FROM product_revenue
ORDER BY category, revenue DESC, name;
```

<!-- result -->
| category | name | revenue | row_number | rank | dense_rank |
|---|---|---|---|---|---|
| Electronics | Laptop 14 | 2560.00 | 1 | 1 | 1 |
| Electronics | Monitor 27 | 1170.00 | 2 | 2 | 2 |
| Electronics | Headphones | 390.00 | 3 | 3 | 3 |
| Electronics | USB-C Cable | 110.00 | 4 | 4 | 4 |
| Furniture | Desk Chair | 570.00 | 1 | 1 | 1 |
| Furniture | Standing Desk | 400.00 | 2 | 2 | 2 |
| Grocery | Coffee Beans 1kg | 250.00 | 1 | 1 | 1 |

*7 rows*
<!-- /result -->

No ties here, so all three agree. A tiny example with ties shows the difference:

```sql run
SELECT player, score,
       row_number() OVER (ORDER BY score DESC) AS row_number,   -- 1,2,3,4: ties broken arbitrarily
       rank()       OVER (ORDER BY score DESC) AS rank,         -- 1,1,3,4: gap after a tie
       dense_rank() OVER (ORDER BY score DESC) AS dense_rank    -- 1,1,2,3: no gap
FROM (VALUES ('ana', 90), ('luis', 90), ('marta', 80), ('john', 70)) AS t(player, score)
ORDER BY score DESC, player;
```

<!-- result -->
| player | score | row_number | rank | dense_rank |
|---|---|---|---|---|
| ana | 90 | 1 | 1 | 1 |
| luis | 90 | 2 | 1 | 1 |
| marta | 80 | 3 | 3 | 2 |
| john | 70 | 4 | 4 | 3 |

*4 rows*
<!-- /result -->

Which one for top-N?
- "Exactly N rows per group, ties don't matter" → `row_number()` **plus a tie-breaker column**.
- "Everyone tied for a place is included" → `rank()` (top 3 might return 4 rows).
- "The top N distinct values" → `dense_rank()`.

### 3.3 Filter on a window function: CTE or QUALIFY

Window functions are computed after `WHERE`, so you can't filter on them there. Two options:

```sql run
-- Portable: compute in a CTE, filter outside (works in T-SQL too)
WITH ranked AS (
  SELECT category, name, unit_price,
         row_number() OVER (PARTITION BY category ORDER BY unit_price DESC, product_id) AS rn
  FROM products
)
SELECT category, name, unit_price
FROM ranked
WHERE rn = 1
ORDER BY category;
```

<!-- result -->
| category | name | unit_price |
|---|---|---|
| Electronics | Laptop 14 | 900.00 |
| Furniture | Standing Desk | 400.00 |
| Grocery | Coffee Beans 1kg | 20.00 |

*3 rows*
<!-- /result -->

```sql run
-- QUALIFY: the WHERE for window functions (DuckDB, Databricks SQL, Snowflake; not T-SQL)
SELECT category, name, unit_price
FROM products
QUALIFY row_number() OVER (PARTITION BY category ORDER BY unit_price DESC, product_id) = 1
ORDER BY category;
```

<!-- result -->
| category | name | unit_price |
|---|---|---|
| Electronics | Laptop 14 | 900.00 |
| Furniture | Standing Desk | 400.00 |
| Grocery | Coffee Beans 1kg | 20.00 |

*3 rows*
<!-- /result -->

### 3.4 The core pattern: latest record per key (deduplication)

A raw CDC feed of customers, where the same customer arrives several times:

```sql run
CREATE TABLE customers_raw AS
SELECT * FROM (VALUES
  (1, 'ana@mail.com',  TIMESTAMP '2024-01-01 10:00', 1),
  (1, 'ana2@mail.com', TIMESTAMP '2024-01-03 10:00', 2),
  (1, 'ana3@mail.com', TIMESTAMP '2024-01-03 10:00', 3),   -- same updated_at as the row above!
  (2, 'luis@corp.co',  TIMESTAMP '2024-01-02 09:00', 4),
  (2, 'old@corp.co',   TIMESTAMP '2024-01-01 09:00', 5)
) AS t(customer_id, email, updated_at, ingestion_id);

SELECT customer_id, email, updated_at
FROM customers_raw
QUALIFY row_number() OVER (
  PARTITION BY customer_id
  ORDER BY updated_at DESC, ingestion_id DESC      -- tie-breaker makes the choice deterministic
) = 1
ORDER BY customer_id;
```

<!-- result -->
| customer_id | email | updated_at |
|---|---|---|
| 1 | ana3@mail.com | 2024-01-03 10:00:00 |
| 2 | luis@corp.co | 2024-01-02 09:00:00 |

*2 rows*
<!-- /result -->

Why the tie-breaker matters: two rows of customer 1 share the same `updated_at`. Without
`ingestion_id DESC`, the engine may pick either one, and on Spark the choice can change between runs
because data is split across partitions differently. A pipeline that gives different output for the
same input is **not idempotent**: reruns and backfills silently change history. Always add a column
that is unique (an ingestion sequence, a file offset, a CDC log sequence number) as the last sort key.

### 3.5 Other ways to deduplicate and when to use them

| Need | Use |
|---|---|
| Exact duplicate rows | `SELECT DISTINCT *` (or `dropDuplicates()` in PySpark) |
| One row per key, any row is fine | `any_value()` with `GROUP BY`, or `dropDuplicates(['key'])` |
| One row per key, the latest | `row_number()` as above (in PySpark, the same window) |
| Latest per key, inside a streaming pipeline | `dropDuplicatesWithinWatermark` or `foreachBatch` + `MERGE` (module 07) |

Another DuckDB/Spark shortcut is `arg_max(email, updated_at)` (Spark: `max_by`), which returns the
email of the row with the largest `updated_at`. It's handy, but with ties it has the same problem.

### 3.6 Top-N per group with ties

Top 2 most expensive products per category, keeping ties (there are none in this data; insert a
second product at 900.00 and run it again to see a third row appear):

```sql run
SELECT category, name, unit_price
FROM products
QUALIFY rank() OVER (PARTITION BY category ORDER BY unit_price DESC) <= 2
ORDER BY category, unit_price DESC, name;
```

<!-- result -->
| category | name | unit_price |
|---|---|---|
| Electronics | Laptop 14 | 900.00 |
| Electronics | Monitor 27 | 300.00 |
| Furniture | Standing Desk | 400.00 |
| Furniture | Desk Chair | 150.00 |
| Grocery | Coffee Beans 1kg | 20.00 |
| Grocery | Green Tea | 8.00 |

*6 rows*
<!-- /result -->

### 3.7 NTILE and PERCENT_RANK

`ntile(4)` splits ordered rows into 4 buckets of (almost) equal size: quartiles for customer
segmentation. `percent_rank()` gives the relative position from 0 to 1.

```sql run
SELECT name, unit_price,
       ntile(4)       OVER (ORDER BY unit_price) AS quartile,
       round(percent_rank() OVER (ORDER BY unit_price), 2) AS pct_rank
FROM products
ORDER BY unit_price;
```

<!-- result -->
| name | unit_price | quartile | pct_rank |
|---|---|---|---|
| Green Tea | 8.00 | 1 | 0 |
| USB-C Cable | 10.00 | 1 | 0.14 |
| Coffee Beans 1kg | 20.00 | 2 | 0.29 |
| Headphones | 80.00 | 2 | 0.43 |
| Desk Chair | 150.00 | 3 | 0.57 |
| Monitor 27 | 300.00 | 3 | 0.71 |
| Standing Desk | 400.00 | 4 | 0.86 |
| Laptop 14 | 900.00 | 4 | 1.0 |

*8 rows*
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `row_number()` without a unique tie-breaker | different "latest" row on reruns | add a unique column as last `ORDER BY` key |
| filtering on a window in `WHERE` | error | CTE + `WHERE`, or `QUALIFY` |
| forgetting `PARTITION BY` | ranks the whole table instead of each group | add the group columns |
| `row_number()` when the business wants ties | a tied product is randomly excluded | `rank()` or `dense_rank()` |
| ordering `DESC` vs `ASC` by accident | keeps the oldest row instead of the newest | read the `ORDER BY` out loud: "newest first" |

## 5. Recap

- Window = per-row value computed from a group of rows; no rows disappear.
- `row_number` (unique), `rank` (gaps), `dense_rank` (no gaps).
- Latest per key: `row_number() OVER (PARTITION BY key ORDER BY ts DESC, unique_tiebreak DESC) = 1`.
- Filter windows with `QUALIFY` or a CTE.

## 6. Check yourself

1. Scores 100, 90, 90, 80: write the `rank` and `dense_rank` of each.
2. Why can't you write `WHERE row_number() OVER (...) = 1`?
3. A teammate's dedup gives different counts on rerun. What do you check first?

<details><summary>Answers</summary>

1. rank: 1, 2, 2, 4 · dense_rank: 1, 2, 2, 3.
2. `WHERE` is evaluated before window functions exist (see the evaluation order in lesson 1).
3. The `ORDER BY` of the window: is the combination of sort columns unique within each key? If not,
   add a deterministic tie-breaker.
</details>

## 7. Practice

`exercises/medium/m04_top_products_per_category.sql`, `exercises/hard/h01_latest_record.sql`.
