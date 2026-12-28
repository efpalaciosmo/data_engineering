# Lesson 3 · Combining tables: joins, grain and fan-out

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1.5 h · **You will be able to:** pick the right join type, find rows that are missing on one
side, and avoid the most expensive bug in analytics: totals that are silently multiplied by a join.

---

## 1. Why this matters

Joins are where wrong numbers come from. A join on a key that is not unique repeats rows, every
`SUM` after it is inflated, and nothing errors. Interviewers love this topic because it separates
people who type joins from people who reason about them.

## 2. The idea: grain first, join second

The **grain** of a table is what one row represents. Say it out loud before every join:

| Table | Grain (one row per…) | Key |
|---|---|---|
| `customers` | customer | `customer_id` |
| `orders` | order | `order_id` |
| `order_items` | order line | (`order_id`, `product_id`) |
| `payments` | payment | `payment_id` (an order can have several) |

Joining A to B keeps A's grain **only if** the join key is unique in B. Join `orders` to `customers`
on `customer_id`: each order finds one customer, so you still have one row per order. Join `orders`
to `payments`: order 104 has two payments, so it now appears twice.

## 3. Step by step

### 3.1 INNER JOIN: only matches

```sql run
SELECT o.order_id, o.status, c.name
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id     -- JOIN means INNER JOIN
WHERE o.order_id <= 104
ORDER BY o.order_id;
```

<!-- result -->
| order_id | status | name |
|---|---|---|
| 101 | completed | Ana Gomez |
| 102 | completed | Ana Gomez |
| 103 | cancelled | Luis Perez |
| 104 | completed | Luis Perez |

*4 rows*
<!-- /result -->

Use short aliases (`o`, `c`) and prefix every column. When someone reads the query later they know
which table each column came from.

### 3.2 LEFT JOIN: keep everything on the left

Customer 10 (Nadia) has never ordered. An inner join drops her; a left join keeps her and fills the
right side with NULL.

```sql run
SELECT c.customer_id, c.name, count(o.order_id) AS orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
ORDER BY orders, c.customer_id
LIMIT 4;
```

<!-- result -->
| customer_id | name | orders |
|---|---|---|
| 10 | Nadia Khan | 0 |
| 3 | Marta Diaz | 1 |
| 5 | Sara Lee | 1 |
| 8 |  camila  rojas | 1 |

*4 rows*
<!-- /result -->

Note `count(o.order_id)`, not `count(*)`: for Nadia the left join produces one row with all order
columns NULL, so `count(*)` would say 1.

### 3.3 The LEFT JOIN that turns into an INNER JOIN

A condition on the right table in `WHERE` runs **after** the join. Unmatched rows have NULL there, the
condition is unknown, and they are removed. Your left join quietly became an inner join.

```sql run
-- Goal: every customer with their COMPLETED orders count, including customers with none.
SELECT c.customer_id, count(o.order_id) AS completed_orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status = 'completed'            -- wrong place
GROUP BY c.customer_id
ORDER BY c.customer_id;
```

<!-- result -->
| customer_id | completed_orders |
|---|---|
| 1 | 4 |
| 2 | 2 |
| 3 | 1 |
| 4 | 2 |
| 5 | 1 |
| 6 | 1 |
| 7 | 2 |
| 8 | 1 |
| 9 | 1 |

*9 rows*
<!-- /result -->

Customer 10 is gone: she has no orders, so her `o.status` is NULL and the `WHERE` removed her. Move the condition into `ON`, so it
decides which right rows match instead of which result rows survive:

```sql run
SELECT c.customer_id, count(o.order_id) AS completed_orders
FROM customers c
LEFT JOIN orders o
  ON o.customer_id = c.customer_id
 AND o.status = 'completed'             -- right place
GROUP BY c.customer_id
ORDER BY c.customer_id;
```

<!-- result -->
| customer_id | completed_orders |
|---|---|
| 1 | 4 |
| 2 | 2 |
| 3 | 1 |
| 4 | 2 |
| 5 | 1 |
| 6 | 1 |
| 7 | 2 |
| 8 | 1 |
| 9 | 1 |
| 10 | 0 |

*10 rows*
<!-- /result -->

### 3.4 Anti join: what is missing?

"Which customers have never ordered?" and "which source rows are not in the target yet?" are the same
question. Three ways to write it:

```sql run
-- 1. NOT EXISTS (works everywhere, safest)
SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id);
```

<!-- result -->
| customer_id | name |
|---|---|
| 10 | Nadia Khan |

*1 row*
<!-- /result -->

```sql run
-- 2. LEFT JOIN ... WHERE right.key IS NULL
SELECT c.customer_id, c.name
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL;
```

<!-- result -->
| customer_id | name |
|---|---|
| 10 | Nadia Khan |

*1 row*
<!-- /result -->

Spark SQL also has `LEFT ANTI JOIN` (and `LEFT SEMI JOIN` for "has a match", without duplicates).
The third way, `NOT IN`, has a trap:

```sql run
-- 3. NOT IN with a NULL in the list: returns nothing at all
SELECT email
FROM newsletter_subscribers
WHERE email NOT IN (SELECT email FROM customers);
```

<!-- result -->
| email |
|---|

*0 rows*
<!-- /result -->

`customers.email` contains NULL. `x NOT IN (a, NULL)` means `x <> a AND x <> NULL`, and `x <> NULL` is
unknown, so no row ever passes. Use `NOT EXISTS`:

```sql run
SELECT n.email
FROM newsletter_subscribers n
WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.email = n.email);
```

<!-- result -->
| email |
|---|
| camila@mail.com |
| guest@web.com |
| NULL |

*3 rows*
<!-- /result -->

(The NULL subscriber comes back because NULL matches nothing. Camila subscribed as `camila@mail.com` but her customer email is `CAMILA@Mail.com`, so she counts as
missing. Lesson 7 normalizes text before comparing.)

### 3.5 FULL OUTER JOIN: both sides

Keeps matched rows plus unmatched rows from both sides. It is the basis of reconciliation (lesson 8):
"what is only in source, only in target, or in both but different?".

```sql run
SELECT coalesce(c.email, n.email) AS email,
       c.customer_id IS NOT NULL  AS is_customer,
       n.email IS NOT NULL        AS is_subscriber
FROM (SELECT * FROM customers WHERE email IS NOT NULL) c
FULL OUTER JOIN (SELECT * FROM newsletter_subscribers WHERE email IS NOT NULL) n
  ON n.email = c.email
ORDER BY email;
```

<!-- result -->
| email | is_customer | is_subscriber |
|---|---|---|
| CAMILA@Mail.com | True | False |
| ana@mail.com | True | True |
| camila@mail.com | False | True |
| elena@mail.com | True | False |
| guest@web.com | False | True |
| john@mail.com | True | True |
| luis@corp.co | True | False |
| nadia@corp.co | True | False |
| pedro@mail.com | True | False |
| sara@corp.co | True | False |

*10 rows*
<!-- /result -->

### 3.6 Fan-out: the bug that inflates totals

Total amount sold and total amount paid per order, for two orders:

```sql run
-- WRONG: items (2 lines) x payments (2 payments) = 4 rows for order 104
SELECT o.order_id,
       sum(i.quantity * i.unit_price * (1 - i.discount)) AS sold,
       sum(p.amount)                                    AS paid
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
JOIN payments    p ON p.order_id = o.order_id
WHERE o.order_id IN (101, 104)
GROUP BY o.order_id
ORDER BY o.order_id;
```

<!-- result -->
| order_id | sold | paid |
|---|---|---|
| 101 | 920.00 | 1840.00 |
| 104 | 560.00 | 560.00 |

*2 rows*
<!-- /result -->

Both rows are wrong. Order 101 has 2 item lines and 1 payment, so its payment is counted twice
(1840 instead of 920). Order 104 has 2 lines and 2 payments, so it becomes 4 rows and both numbers
double (560 instead of 280). **Fix: aggregate each child table to the order grain first, then join.**

```sql run
WITH sold AS (
  SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS sold
  FROM order_items GROUP BY order_id
), paid AS (
  SELECT order_id, sum(amount) AS paid
  FROM payments GROUP BY order_id
)
SELECT o.order_id, s.sold, p.paid
FROM orders o
LEFT JOIN sold s ON s.order_id = o.order_id
LEFT JOIN paid p ON p.order_id = o.order_id
WHERE o.order_id IN (101, 104)
ORDER BY o.order_id;
```

<!-- result -->
| order_id | sold | paid |
|---|---|---|
| 101 | 920.00 | 920.00 |
| 104 | 280.00 | 280.00 |

*2 rows*
<!-- /result -->

A quick test you can run on any join: compare `count(*)` before and after. If the join should keep
the grain and the count grew, you have fan-out.

### 3.7 Joining on columns that can be NULL

`NULL = NULL` is unknown, so rows with a NULL key never match. Stores with `city` NULL (Online) don't
match customers with `city` NULL (Sara):

```sql run
SELECT s.name AS store, c.name AS customer
FROM stores s
JOIN customers c ON c.city = s.city
ORDER BY store, customer;
```

<!-- result -->
| store | customer |
|---|---|
| Austin Mall | John Smith |
| Bogota Centro |  camila  rojas |
| Bogota Centro | Ana Gomez |

*3 rows*
<!-- /result -->

If NULL should match NULL, use `ON c.city IS NOT DISTINCT FROM s.city` (Spark: `<=>`). Usually it
should not, and dropping those rows is what you want; just make it a decision, not an accident.

### 3.8 CROSS JOIN

Every row with every row. Useful with tiny tables, for example every store for every month to build a
report that shows zeros (lesson 7 builds a date spine).

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| joining on a non-unique key | rows multiplied, inflated sums | check grain; aggregate first |
| filter on right table in `WHERE` after `LEFT JOIN` | unmatched rows vanish | put it in `ON` |
| `NOT IN (subquery)` with NULLs | empty result | `NOT EXISTS` |
| `count(*)` after a left join | counts 1 for no match | `count(right.key)` |
| `DISTINCT` to hide duplicates | hides a wrong join, slow | fix the join |
| unqualified column names | ambiguous or wrong column | alias every table, prefix every column |

## 5. Recap

- Say the grain of both sides; a join keeps the left grain only if the key is unique on the right.
- Inner = matches, left = all left rows, full = everything, anti = no match, semi = has a match.
- Right-table conditions for a left join go in `ON`.
- Use `NOT EXISTS`, never `NOT IN`, against a nullable subquery.
- Aggregate child tables to the parent grain before joining them together.

## 6. Check yourself

1. `orders` has 18 rows. How many rows does `orders JOIN payments ON order_id` return, and why is it not 18?
2. Rewrite "customers who have at least one cancelled order" without duplicates and without `DISTINCT`.
3. Why does `LEFT JOIN orders o ... WHERE o.status <> 'cancelled'` drop customer 10?

<details><summary>Answers</summary>

1. **17.** Orders without payments (103 cancelled, 107 returned, 115 cancelled) disappear, and orders
   104 and 110 appear twice because they have two payments: 18 - 3 + 2 = 17.
2. `SELECT * FROM customers c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND o.status = 'cancelled')`.
3. For customer 10 `o.status` is NULL, `NULL <> 'cancelled'` is unknown, and `WHERE` drops unknown rows.
</details>

## 7. Practice

`exercises/easy/e07_customers_without_orders.sql`, `e08_top_customers.sql`,
`exercises/medium/m01_order_totals_no_fanout.sql`.
