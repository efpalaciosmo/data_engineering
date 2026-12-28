# Lesson 4 · Building queries in steps: subqueries, CTEs and set operations

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1 h · **You will be able to:** break a hard question into small named steps, compare a row
with a value computed from other rows, and stack or diff result sets.

---

## 1. Why this matters

Real transformations are rarely one `SELECT`. A silver-to-gold job is usually: clean, then
deduplicate, then join, then aggregate. Common table expressions (CTEs) let you write exactly those
steps, in that order, with names. Reviewers can read them, and you can debug them by running one step
at a time.

## 2. The idea

A query returns a table, so you can use a query anywhere a table is expected:

- in `FROM` (a *derived table*),
- in `WHERE`/`SELECT` as a value or a list (a *subquery*),
- named up front with `WITH name AS (…)` (a *CTE*), then used like a table.

## 3. Step by step

### 3.1 A subquery that returns one value

Which products cost more than the average product?

```sql run
SELECT name, unit_price
FROM products
WHERE unit_price > (SELECT avg(unit_price) FROM products)
ORDER BY unit_price DESC;
```

<!-- result -->
| name | unit_price |
|---|---|
| Laptop 14 | 900.00 |
| Standing Desk | 400.00 |
| Monitor 27 | 300.00 |

*3 rows*
<!-- /result -->

The inner query runs once and returns a single number (a *scalar subquery*).

### 3.2 A correlated subquery

Which products cost more than the average **of their own category**? Now the inner query depends on
the outer row (`p.category`), so conceptually it runs once per row:

```sql run
SELECT p.category, p.name, p.unit_price
FROM products p
WHERE p.unit_price > (SELECT avg(p2.unit_price)
                      FROM products p2
                      WHERE p2.category = p.category)
ORDER BY p.category, p.unit_price DESC;
```

<!-- result -->
| category | name | unit_price |
|---|---|---|
| Electronics | Laptop 14 | 900.00 |
| Furniture | Standing Desk | 400.00 |
| Grocery | Coffee Beans 1kg | 20.00 |

*3 rows*
<!-- /result -->

Modern engines rewrite this into a join, so it's not necessarily slow. Lesson 6 shows a cleaner way
with a window function: `avg(unit_price) OVER (PARTITION BY category)`.

### 3.3 CTEs: name each step

Same question, written as steps. Each CTE can use the ones before it.

```sql run
WITH category_avg AS (
  SELECT category, avg(unit_price) AS avg_price
  FROM products
  GROUP BY category
)
SELECT p.category, p.name, p.unit_price, round(a.avg_price, 2) AS category_avg
FROM products p
JOIN category_avg a USING (category)        -- USING (col) = ON a.col = p.col, one output column
WHERE p.unit_price > a.avg_price
ORDER BY p.category, p.unit_price DESC;
```

<!-- result -->
| category | name | unit_price | category_avg |
|---|---|---|---|
| Electronics | Laptop 14 | 900.00 | 322.5 |
| Furniture | Standing Desk | 400.00 | 275.0 |
| Grocery | Coffee Beans 1kg | 20.00 | 14.0 |

*3 rows*
<!-- /result -->

A longer pipeline-shaped example: revenue per customer for completed orders, then compare each
customer with the overall average.

```sql run
WITH order_revenue AS (           -- step 1: one row per order
  SELECT o.order_id, o.customer_id,
         sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue
  FROM orders o
  JOIN order_items i USING (order_id)
  WHERE o.status = 'completed'
  GROUP BY o.order_id, o.customer_id
),
customer_revenue AS (             -- step 2: one row per customer
  SELECT customer_id, sum(revenue) AS revenue, count(*) AS orders
  FROM order_revenue
  GROUP BY customer_id
),
overall AS (                      -- step 3: one row in total
  SELECT avg(revenue) AS avg_customer_revenue FROM customer_revenue
)
SELECT c.customer_id, c.orders, c.revenue,
       c.revenue > o.avg_customer_revenue AS above_average
FROM customer_revenue c
CROSS JOIN overall o              -- one-row table: safe to cross join
ORDER BY c.revenue DESC;
```

<!-- result -->
| customer_id | orders | revenue | above_average |
|---|---|---|---|
| 1 | 4 | 1300.00 | True |
| 2 | 2 | 1090.00 | True |
| 5 | 1 | 930.00 | True |
| 4 | 2 | 730.00 | True |
| 6 | 1 | 550.00 | False |
| 7 | 2 | 370.00 | False |
| 8 | 1 | 320.00 | False |
| 3 | 1 | 120.00 | False |
| 9 | 1 | 40.00 | False |

*9 rows*
<!-- /result -->

Debugging tip: to check step 2, temporarily change the final `SELECT` to `SELECT * FROM customer_revenue`.
Write a comment with the grain of each step, as above. That habit prevents most fan-out bugs.

### 3.4 EXISTS and IN with subqueries

`IN (subquery)` and `EXISTS` both answer "is there a match?". `EXISTS` stops at the first match and is
null-safe, so prefer it for "has any" checks (lesson 3 showed the `NOT IN` trap).

```sql run
-- Products that were sold at least once at a discount
SELECT p.product_id, p.name
FROM products p
WHERE EXISTS (SELECT 1 FROM order_items i
              WHERE i.product_id = p.product_id AND i.discount > 0)
ORDER BY p.product_id;
```

<!-- result -->
| product_id | name |
|---|---|
| 1 | Laptop 14 |
| 4 | Desk Chair |
| 6 | Coffee Beans 1kg |
| 8 | Monitor 27 |

*4 rows*
<!-- /result -->

### 3.5 Set operations: UNION, INTERSECT, EXCEPT

They combine two results with the **same number of columns and compatible types**, matched by
position (not by name).

| Operation | Returns | Duplicates |
|---|---|---|
| `UNION ALL` | all rows from both | kept (fast, no sort) |
| `UNION` | all rows from both | removed (needs a sort/hash) |
| `INTERSECT` | rows in both | removed |
| `EXCEPT` | rows in the first but not the second | removed |

```sql run
-- Every email we know about, and where it came from
SELECT email, 'customer' AS source FROM customers WHERE email IS NOT NULL
UNION ALL
SELECT email, 'newsletter'         FROM newsletter_subscribers WHERE email IS NOT NULL
ORDER BY email, source;
```

<!-- result -->
| email | source |
|---|---|
| CAMILA@Mail.com | customer |
| ana@mail.com | customer |
| ana@mail.com | newsletter |
| camila@mail.com | newsletter |
| elena@mail.com | customer |
| guest@web.com | newsletter |
| john@mail.com | customer |
| john@mail.com | newsletter |
| luis@corp.co | customer |
| nadia@corp.co | customer |
| pedro@mail.com | customer |
| sara@corp.co | customer |

*12 rows*
<!-- /result -->

```sql run
-- Customers' emails that are not subscribed (exact text match)
SELECT email FROM customers WHERE email IS NOT NULL
EXCEPT
SELECT email FROM newsletter_subscribers
ORDER BY email;
```

<!-- result -->
| email |
|---|
| CAMILA@Mail.com |
| elena@mail.com |
| luis@corp.co |
| nadia@corp.co |
| pedro@mail.com |
| sara@corp.co |

*6 rows*
<!-- /result -->

Two things to know about `EXCEPT` and `INTERSECT`: they treat NULLs as equal (unlike joins), and they
compare **whole rows**. That makes `EXCEPT` a quick data diff: `SELECT * FROM source EXCEPT SELECT * FROM target`
lists rows that are new or changed. Run it both ways to see the full picture.

Use `UNION ALL` unless you need duplicates removed. `UNION` silently deduplicates, which can hide a
real duplicate problem and costs a shuffle on Spark.

### 3.6 Recursive CTEs (good to know)

`WITH RECURSIVE` builds rows from earlier rows: a sequence, an org chart, a bill of materials.

```sql run
WITH RECURSIVE n(i) AS (
  SELECT 1
  UNION ALL
  SELECT i + 1 FROM n WHERE i < 5
)
SELECT i, i * i AS square FROM n;
```

<!-- result -->
| i | square |
|---|---|
| 1 | 1 |
| 2 | 4 |
| 3 | 9 |
| 4 | 16 |
| 5 | 25 |

*5 rows*
<!-- /result -->

To generate dates, prefer the built-in `generate_series` / `range` (lesson 7). Spark SQL supports
recursive CTEs only in recent runtimes, so in Databricks you usually use `sequence()` + `explode()`.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| scalar subquery returns 2+ rows | runtime error | aggregate, or use `IN`/`EXISTS` |
| `UNION` when you meant `UNION ALL` | rows silently deduplicated | use `UNION ALL` by default |
| set operation with columns in different order | wrong data in the right-named column | list columns explicitly in the same order |
| one 200-line query | impossible to debug | CTEs, one grain per step, comment the grain |
| `EXCEPT` in one direction only | misses rows that exist only in the target | run both directions |

## 5. Recap

- A query is a table: put it in `FROM`, in `WHERE`, or name it with `WITH`.
- CTEs = readable steps. Comment the grain of each step.
- `EXISTS` for "has any", `NOT EXISTS` for "has none".
- `UNION ALL` stacks, `EXCEPT` diffs, `INTERSECT` finds common rows; columns match by position.

## 6. Check yourself

1. What is the difference between a correlated and a non-correlated subquery?
2. `SELECT 1 UNION SELECT 1 UNION ALL SELECT 1` returns how many rows?
3. How would you check that two tables have exactly the same rows?

<details><summary>Answers</summary>

1. A correlated subquery references a column of the outer query, so its result depends on the current
   outer row. A non-correlated one can be computed once.
2. **2.** Set operations run left to right: `SELECT 1 UNION SELECT 1` gives one row, then `UNION ALL`
   adds another.
3. `(A EXCEPT B)` and `(B EXCEPT A)` must both be empty. If duplicates matter, also compare
   `count(*)` (or use `EXCEPT ALL` where available).
</details>

## 7. Practice

`exercises/easy/e09_emails_not_subscribed.sql`, `exercises/medium/m02_orders_above_customer_avg.sql`,
`m03_category_share.sql`.
