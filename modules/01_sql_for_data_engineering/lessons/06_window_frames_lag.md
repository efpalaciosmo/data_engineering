# Lesson 6 · Window functions II: running totals, moving averages, LAG and LEAD

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1.5 h · **You will be able to:** compute running and moving aggregates with the frame you
actually mean, compare each row with the previous one, and compute shares of a total.

---

## 1. Why this matters

Month-over-month growth, 7-day averages, "days since previous purchase", cumulative revenue: these are
gold-layer metrics in every company, and they are all window functions. The subtle part is the
**frame**, and getting it wrong gives numbers that look plausible but are wrong.

## 2. The idea

With `ORDER BY` inside `OVER`, an aggregate window becomes cumulative: each row sees the rows from the
start of its partition up to itself. The **frame clause** lets you choose exactly which neighbours a
row sees.

```text
sum(x) OVER (
  PARTITION BY p
  ORDER BY o
  ROWS  BETWEEN 2 PRECEDING AND CURRENT ROW     -- by position: the previous 2 rows
  RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW   -- by value: rows within 6 days of me
)
```

## 3. Step by step

We work on daily revenue of completed orders. This page creates a view once, so each example below
stays short (a view is a saved query; in Databricks you'd use a table or a temp view):

```sql setup
CREATE VIEW daily AS
SELECT o.order_ts::DATE AS day,
       sum(i.quantity * i.unit_price * (1 - i.discount))::DOUBLE AS revenue
FROM orders o JOIN order_items i USING (order_id)
WHERE o.status = 'completed'
GROUP BY 1;
```

```sql run
SELECT * FROM daily ORDER BY day;
```

<!-- result -->
| day | revenue |
|---|---|
| 2024-01-10 | 920.0 |
| 2024-01-25 | 60.0 |
| 2024-02-03 | 280.0 |
| 2024-02-10 | 120.0 |
| 2024-02-20 | 570.0 |
| 2024-03-05 | 930.0 |
| 2024-03-07 | 90.0 |
| 2024-03-12 | 550.0 |
| 2024-03-20 | 40.0 |
| 2024-04-02 | 160.0 |
| 2024-04-05 | 320.0 |
| 2024-04-18 | 810.0 |
| 2024-05-03 | 230.0 |
| 2024-05-04 | 40.0 |
| 2024-05-20 | 330.0 |

*15 rows*
<!-- /result -->

### 3.1 Share of total (no ORDER BY)

Without `ORDER BY`, the window is the whole partition, so `sum(x) OVER ()` is the grand total on every row.

```sql run
SELECT day, revenue,
       round(100 * revenue / sum(revenue) OVER (), 1) AS pct_of_total
FROM daily
ORDER BY revenue DESC
LIMIT 5;
```

<!-- result -->
| day | revenue | pct_of_total |
|---|---|---|
| 2024-03-05 | 930.0 | 17.1 |
| 2024-01-10 | 920.0 | 16.9 |
| 2024-04-18 | 810.0 | 14.9 |
| 2024-02-20 | 570.0 | 10.5 |
| 2024-03-12 | 550.0 | 10.1 |

*5 rows*
<!-- /result -->

### 3.2 Running total

```sql run
SELECT day, revenue,
       sum(revenue) OVER (ORDER BY day) AS running_total
FROM daily
ORDER BY day;
```

<!-- result -->
| day | revenue | running_total |
|---|---|---|
| 2024-01-10 | 920.0 | 920.0 |
| 2024-01-25 | 60.0 | 980.0 |
| 2024-02-03 | 280.0 | 1260.0 |
| 2024-02-10 | 120.0 | 1380.0 |
| 2024-02-20 | 570.0 | 1950.0 |
| 2024-03-05 | 930.0 | 2880.0 |
| 2024-03-07 | 90.0 | 2970.0 |
| 2024-03-12 | 550.0 | 3520.0 |
| 2024-03-20 | 40.0 | 3560.0 |
| 2024-04-02 | 160.0 | 3720.0 |
| 2024-04-05 | 320.0 | 4040.0 |
| 2024-04-18 | 810.0 | 4850.0 |
| 2024-05-03 | 230.0 | 5080.0 |
| 2024-05-04 | 40.0 | 5120.0 |
| 2024-05-20 | 330.0 | 5450.0 |

*15 rows*
<!-- /result -->

### 3.3 The default frame trap

With `ORDER BY` and no frame, the default is
`RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. **RANGE** means "all rows whose order value is
≤ mine", so rows with the **same** order value are added together:

```sql run
SELECT id, grp, x,
       sum(x) OVER (ORDER BY grp)                                            AS default_range,
       sum(x) OVER (ORDER BY grp ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
FROM (VALUES (1, 'a', 10), (2, 'a', 20), (3, 'b', 5)) AS t(id, grp, x)
ORDER BY id;
```

<!-- result -->
| id | grp | x | default_range | rows_frame |
|---|---|---|---|---|
| 1 | a | 10 | 30 | 10 |
| 2 | a | 20 | 30 | 30 |
| 3 | b | 5 | 35 | 35 |

*3 rows*
<!-- /result -->

Both `a` rows get 30 with the default frame. With `ROWS` you get a true row-by-row running total
(10, 30, 35), but then the order among tied rows is arbitrary, so add a tie-breaker to `ORDER BY`.

The same default explains the famous `last_value` surprise: with the default frame, the "last" row of
the window is the current row.

```sql run
SELECT day, revenue,
       last_value(revenue) OVER (ORDER BY day)                         AS looks_wrong,
       last_value(revenue) OVER (ORDER BY day
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)  AS real_last
FROM daily
ORDER BY day
LIMIT 3;
```

<!-- result -->
| day | revenue | looks_wrong | real_last |
|---|---|---|---|
| 2024-01-10 | 920.0 | 920.0 | 330.0 |
| 2024-01-25 | 60.0 | 60.0 | 330.0 |
| 2024-02-03 | 280.0 | 280.0 | 330.0 |

*3 rows*
<!-- /result -->

### 3.4 Moving average: ROWS vs RANGE

"7-day moving average" usually means the 7 **calendar** days ending today. Days without sales have no
row, so `ROWS 6 PRECEDING` would reach back further than 7 days. Use a `RANGE` frame on the date:

```sql run
SELECT day, revenue,
       round(avg(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS last_7_rows,
       round(avg(revenue) OVER (ORDER BY day
             RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW), 2)                 AS last_7_days
FROM daily
ORDER BY day;
```

<!-- result -->
| day | revenue | last_7_rows | last_7_days |
|---|---|---|---|
| 2024-01-10 | 920.0 | 920.0 | 920.0 |
| 2024-01-25 | 60.0 | 490.0 | 60.0 |
| 2024-02-03 | 280.0 | 420.0 | 280.0 |
| 2024-02-10 | 120.0 | 345.0 | 120.0 |
| 2024-02-20 | 570.0 | 390.0 | 570.0 |
| 2024-03-05 | 930.0 | 480.0 | 930.0 |
| 2024-03-07 | 90.0 | 424.29 | 510.0 |
| 2024-03-12 | 550.0 | 371.43 | 320.0 |
| 2024-03-20 | 40.0 | 368.57 | 40.0 |
| 2024-04-02 | 160.0 | 351.43 | 160.0 |
| 2024-04-05 | 320.0 | 380.0 | 240.0 |
| 2024-04-18 | 810.0 | 414.29 | 810.0 |
| 2024-05-03 | 230.0 | 314.29 | 230.0 |
| 2024-05-04 | 40.0 | 307.14 | 135.0 |
| 2024-05-20 | 330.0 | 275.71 | 330.0 |

*15 rows*
<!-- /result -->

On 2024-02-03 the `ROWS` version averages it with January days; the `RANGE` version only looks at
2024-01-28 … 2024-02-03, where there are no other completed sales, so it equals the day's own revenue.
Another common approach is to build a date spine (one row per day, zeros included, lesson 7) and then
`ROWS 6 PRECEDING` is correct, and it also averages in the zero days, which is often what the business
means. Ask which one they want.

### 3.5 LAG and LEAD: look at the previous or next row

`lag(x)` is the value from the previous row in the window, `lead(x)` from the next one. Days between
consecutive orders of the same customer:

```sql run
SELECT customer_id, order_id, order_ts::DATE AS day,
       lag(order_ts::DATE) OVER w                          AS previous_day,
       date_diff('day', lag(order_ts) OVER w, order_ts)    AS days_since_previous
FROM orders
WHERE status = 'completed' AND customer_id IN (1, 4)
WINDOW w AS (PARTITION BY customer_id ORDER BY order_ts)    -- named window, reused
ORDER BY customer_id, order_ts;
```

<!-- result -->
| customer_id | order_id | day | previous_day | days_since_previous |
|---|---|---|---|---|
| 1 | 101 | 2024-01-10 | NULL | NULL |
| 1 | 102 | 2024-01-25 | 2024-01-10 | 15 |
| 1 | 109 | 2024-03-07 | 2024-01-25 | 42 |
| 1 | 116 | 2024-05-03 | 2024-03-07 | 57 |
| 4 | 106 | 2024-02-20 | NULL | NULL |
| 4 | 112 | 2024-04-02 | 2024-02-20 | 42 |

*6 rows*
<!-- /result -->

`lag(x, 2)` looks two rows back, and `lag(x, 1, 0)` returns 0 instead of NULL on the first row.

### 3.6 Month-over-month growth

Aggregate first (one row per month), then compare each month with the previous one:

```sql run
WITH monthly AS (
  SELECT date_trunc('month', day)::DATE AS month, sum(revenue) AS revenue
  FROM daily GROUP BY 1
)
SELECT month, revenue,
       lag(revenue) OVER (ORDER BY month)                                         AS prev_month,
       round(100.0 * (revenue - lag(revenue) OVER (ORDER BY month))
             / lag(revenue) OVER (ORDER BY month), 1)                             AS growth_pct
FROM monthly
ORDER BY month;
```

<!-- result -->
| month | revenue | prev_month | growth_pct |
|---|---|---|---|
| 2024-01-01 | 980.0 | NULL | NULL |
| 2024-02-01 | 970.0 | 980.0 | -1.0 |
| 2024-03-01 | 1610.0 | 970.0 | 66.0 |
| 2024-04-01 | 1290.0 | 1610.0 | -19.9 |
| 2024-05-01 | 600.0 | 1290.0 | -53.5 |

*5 rows*
<!-- /result -->

If a month has no sales at all it has no row, and `lag` silently compares with two months ago. A date
spine fixes that too.

### 3.7 FIRST_VALUE and the customer's first order

```sql run
SELECT DISTINCT customer_id,
       first_value(order_id) OVER (PARTITION BY customer_id ORDER BY order_ts) AS first_order,
       min(order_ts) OVER (PARTITION BY customer_id)::DATE                     AS first_day,
       count(*) OVER (PARTITION BY customer_id)                                AS orders
FROM orders
ORDER BY customer_id;
```

<!-- result -->
| customer_id | first_order | first_day | orders |
|---|---|---|---|
| 1 | 101 | 2024-01-10 | 4 |
| 2 | 103 | 2024-01-28 | 3 |
| 3 | 105 | 2024-02-10 | 1 |
| 4 | 106 | 2024-02-20 | 3 |
| 5 | 108 | 2024-03-05 | 1 |
| 6 | 110 | 2024-03-12 | 2 |
| 7 | 111 | 2024-03-20 | 2 |
| 8 | 113 | 2024-04-05 | 1 |
| 9 | 117 | 2024-05-04 | 1 |

*9 rows*
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| relying on the default frame | ties summed together, `last_value` = current row | write the frame explicitly |
| `ROWS n PRECEDING` for "last n days" with missing days | window reaches further back than n days | `RANGE INTERVAL` or a date spine |
| `lag` before aggregating | compares order lines, not months | aggregate to the grain you compare |
| dividing by `lag(...)` that is 0 or NULL | error or NULL | `nullif(lag(x) OVER w, 0)` |
| repeating the same `OVER (...)` 5 times | hard to read, easy to make inconsistent | `WINDOW w AS (...)` |

## 5. Recap

- `OVER ()` = whole partition; add `ORDER BY` = cumulative; add a frame = exactly the rows you choose.
- `ROWS` counts rows, `RANGE` measures distance in the order value.
- `lag`/`lead` compare with neighbours; aggregate to the right grain first.
- Name a reused window with `WINDOW w AS (...)`.

## 6. Check yourself

1. What does `sum(x) OVER (ORDER BY d)` return on two rows that share the same `d`?
2. Write the frame for "the current row and the 2 rows after it".
3. Why is `ROWS BETWEEN 29 PRECEDING AND CURRENT ROW` not a 30-day average on raw orders?

<details><summary>Answers</summary>

1. The same value on both rows: the running total including both of them (default `RANGE` frame).
2. `ROWS BETWEEN CURRENT ROW AND 2 FOLLOWING`.
3. It covers the last 30 **rows**. With several orders per day or days without orders, that is not
   30 calendar days. Aggregate per day and use a date spine, or use a `RANGE` frame.
</details>

## 7. Practice

`exercises/medium/m05_month_over_month.sql`, `m07_days_between_orders.sql`,
`exercises/hard/h02_running_and_moving.sql`.
