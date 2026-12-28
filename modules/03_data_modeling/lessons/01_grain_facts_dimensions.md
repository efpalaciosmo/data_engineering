# Lesson 1 · From application tables to analytics: grain, facts and dimensions

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 2 h · **You will be able to:** explain why analytics uses a different model than the application database, state the grain of any table, and split a business process into facts and dimensions.

---

## 1. Why this matters

Almost every wrong number in a report comes from a model problem, not from a syntax problem: a total
that doubles after a join, a metric that means two things, history that silently changed. "Design a
data model for X" is also the most common system design question for data engineers.

## 2. The idea

Two kinds of systems ask two kinds of questions.

| | OLTP (the application database) | OLAP (warehouse, lakehouse) |
|---|---|---|
| typical question | "show order 104" | "revenue by category and month for two years" |
| access | few rows, by key, many writes | millions of rows, scans and aggregates, few writers |
| model | **normalized**: each fact stored once | **dimensional**: denormalized for reading |
| storage | row-oriented | columnar (Parquet, Delta, VertiPaq) |

Normalization protects writes: a customer's city lives in one row, so it cannot contradict itself.
A dimensional model protects reads: every question is "aggregate a **fact** table, grouped by
attributes of **dimension** tables".

## 3. Step by step

### 3.1 Normalization in one example

This wide table is what an export from a spreadsheet looks like:

```sql run
SELECT o.order_id, c.name AS customer, c.city, p.name AS product, p.category, i.quantity
FROM orders o
JOIN customers c USING (customer_id)
JOIN order_items i USING (order_id)
JOIN products p USING (product_id)
WHERE o.order_id IN (101, 108)
ORDER BY o.order_id, product;
```

<!-- result -->
| order_id | customer | city | product | category | quantity |
|---|---|---|---|---|---|
| 101 | Ana Gomez | Bogota | Laptop 14 | Electronics | 1 |
| 101 | Ana Gomez | Bogota | USB-C Cable | Electronics | 2 |
| 108 | Sara Lee | NULL | Headphones | Electronics | 1 |
| 108 | Sara Lee | NULL | Laptop 14 | Electronics | 1 |

*4 rows*
<!-- /result -->

The customer's city and the product's category repeat on every line. If Ana moves, many rows must
change, and missing one creates two truths. The normal forms remove that:

- **1NF:** one value per cell (no lists such as `'laptop, cable'`).
- **2NF:** every non-key column depends on the **whole** key. In `order_items(order_id, product_id)`,
  the category depends only on `product_id`, so it belongs in `products`.
- **3NF:** no non-key column depends on another non-key column. If `city` determines `country`, the pair
  belongs in its own table.

Analytics then **denormalizes on purpose**: a product dimension repeats the category on every product,
because one join is cheaper and clearer than four.

### 3.2 Grain: the sentence that comes first

The **grain** is what one row means. Say it before choosing columns.

| Table | Grain | Key that proves it |
|---|---|---|
| `orders` | one row per order | `order_id` |
| `order_items` | one row per product in an order | `order_id, product_id` |
| `payments` | one row per payment, **several per order** | `payment_id` |

A grain is a claim, so test it. A grain check returns no rows when the claim holds:

```sql run
SELECT order_id, product_id, count(*) AS n
FROM order_items
GROUP BY order_id, product_id
HAVING count(*) > 1;
```

<!-- result -->
| order_id | product_id | n |
|---|---|---|

*0 rows*
<!-- /result -->

```sql run
-- payments is NOT one row per order
SELECT order_id, count(*) AS n_payments, sum(amount) AS paid
FROM payments
GROUP BY order_id
HAVING count(*) > 1
ORDER BY order_id;
```

<!-- result -->
| order_id | n_payments | paid |
|---|---|---|
| 104 | 2 | 280.00 |
| 110 | 2 | 550.00 |

*2 rows*
<!-- /result -->

### 3.3 What mixed grain does to a sum

Joining two child tables of `orders` multiplies rows (**fan-out**):

```sql run
SELECT sum(i.quantity * i.unit_price * (1 - i.discount)) AS revenue_wrong
FROM order_items i
JOIN payments p USING (order_id)
WHERE i.order_id = 104;
```

<!-- result -->
| revenue_wrong |
|---|
| 560.00 |

*1 row*
<!-- /result -->

```sql run
-- Right: one table, one grain
SELECT sum(quantity * unit_price * (1 - discount)) AS revenue
FROM order_items
WHERE order_id = 104;
```

<!-- result -->
| revenue |
|---|
| 280.00 |

*1 row*
<!-- /result -->

Order 104 has two payments, so every line was counted twice. A model prevents this by giving each
grain its own fact table.

### 3.4 Facts and dimensions

Take the business process "a customer buys products". Ask:

- **What do we measure?** quantity, amount, discount → **facts** (numbers you add up).
- **How do we slice it?** by date, customer, product, store → **dimensions** (descriptive text).

```text
                 dim_date
                    |
   dim_customer -- fact_sales -- dim_product
                    |
                 dim_store
```

This is a **star schema**. A **snowflake** normalizes the dimensions (product → category table); it
saves little space and costs joins, so prefer the star.

### 3.5 The four steps of dimensional design (Kimball)

1. Choose the **business process** (sales, payments, shipments).
2. Declare the **grain** ("one row per order line").
3. Choose the **dimensions** that describe one row of that grain.
4. Choose the **facts** measured at that grain.

The order matters. A measure that does not fit the grain (the payment amount on an order-line fact)
belongs in another fact table.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| grain never written down | totals differ between reports | write it as one sentence in the table comment |
| header amounts copied onto line rows | order total multiplied by the number of lines | keep line measures on lines, or allocate |
| one fact table for two processes | NULL-filled columns and double counting | one fact per process, shared dimensions |
| text attributes left in the fact table | huge table, inconsistent spellings | move them to a dimension |
| normalizing dimensions "to save space" | slow queries, confused analysts | denormalize: dimensions are small |

## 5. Recap

- OLTP is normalized to make writes safe; analytics is dimensional to make reads correct and simple.
- Grain first. Facts are measures at that grain; dimensions are the context.
- Never sum a measure across a join that changes the grain.
- Star schema by default.

## 6. Interview questions

1. What is the grain of a table, and why do you decide it first?
2. When would you denormalize, and what do you give up?
3. Two dashboards show different revenue. How do you investigate?

<details><summary>Answers</summary>

1. What one row represents. It decides which measures and dimensions are valid; without it, sums are
   not defined.
2. For read-heavy analytics: fewer joins and a simpler model. You give up single-point updates and
   must handle history and reloads in the pipeline.
3. Compare definitions (statuses, gross or net, time zone), then the grain of each source, then look
   for fan-out in joins, then late or duplicated data. Reconcile on one day until the difference is zero.
</details>

## 7. Practice

`exercises/easy/e01_grain_check.sql`, `exercises/easy/e04_additivity.sql`.
