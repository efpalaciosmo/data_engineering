# Lesson 3 · History: slowly changing dimensions and point-in-time joins

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 2 h · **You will be able to:** choose the SCD type a requirement needs, build a type 2 dimension from snapshots, join facts to the version that was valid at the time, and handle late data.

---

## 1. Why this matters

A customer moves from Bogota to Medellin. Do last year's sales move with them? Both answers are
legitimate, and the model has to say which one it gives. SCD type 2 is the most frequent modeling
question in data engineering interviews.

## 2. The idea

| Type | When the attribute changes | Use it when |
|---|---|---|
| 0 | keep the original forever | birth date, original signup channel |
| 1 | overwrite | typo fixes, attributes whose history nobody needs |
| 2 | **add a row**, close the old one | you must report "as it was" |
| 3 | keep the previous value in another column | exactly one step back is enough |
| 4 | move fast-changing attributes to their own table | churn that would explode type 2 |
| 6 | type 2 rows that also carry the current value | you need both "as it was" and "as it is now" |

A type 2 row has `valid_from`, `valid_to` and usually `is_current`. Intervals are **half open**,
`[valid_from, valid_to)`, so consecutive versions never overlap and never leave a gap.

## 3. Step by step

### 3.1 The input: daily or monthly full extracts

```sql run
SELECT snapshot_date, customer_id, city
FROM customer_snapshots
WHERE customer_id = 1
ORDER BY snapshot_date;
```

<!-- result -->
| snapshot_date | customer_id | city |
|---|---|---|
| 2024-01-01 | 1 | Bogota |
| 2024-02-01 | 1 | Bogota |
| 2024-03-01 | 1 | Medellin |
| 2024-04-01 | 1 | Medellin |
| 2024-05-01 | 1 | Bogota |

*5 rows*
<!-- /result -->

Ana is in Bogota, then Medellin, then Bogota again: **three** versions, not two. Grouping by city would
merge the two Bogota periods and invent history.

### 3.2 Build type 2: keep only the rows where something changed

```sql setup
CREATE TABLE dim_customer_scd2 AS
WITH flagged AS (
  SELECT customer_id, city, snapshot_date,
         lag(city) OVER (PARTITION BY customer_id ORDER BY snapshot_date) AS previous_city
  FROM customer_snapshots
),
changes AS (
  SELECT customer_id, city, snapshot_date AS valid_from
  FROM flagged
  WHERE previous_city IS DISTINCT FROM city
)
SELECT row_number() OVER (ORDER BY customer_id, valid_from) AS customer_sk,
       customer_id, city, valid_from,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) AS valid_to,
       lead(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) IS NULL AS is_current
FROM changes;
```

```sql run
SELECT * FROM dim_customer_scd2 ORDER BY customer_sk;
```

<!-- result -->
| customer_sk | customer_id | city | valid_from | valid_to | is_current |
|---|---|---|---|---|---|
| 1 | 1 | Bogota | 2024-01-01 | 2024-03-01 | False |
| 2 | 1 | Medellin | 2024-03-01 | 2024-05-01 | False |
| 3 | 1 | Bogota | 2024-05-01 | NULL | True |
| 4 | 2 | Medellin | 2024-01-01 | 2024-02-01 | False |
| 5 | 2 | Cartagena | 2024-02-01 | 2024-04-01 | False |
| 6 | 2 | Medellin | 2024-04-01 | NULL | True |

*6 rows*
<!-- /result -->

`IS DISTINCT FROM` compares NULLs as values. With `<>`, a change from NULL to a city is lost.

### 3.3 Point-in-time join: the version valid when the fact happened

```sql run
SELECT o.order_id, o.customer_id, CAST(o.order_ts AS DATE) AS order_date, d.city AS city_at_order
FROM orders o
JOIN dim_customer_scd2 d
  ON d.customer_id = o.customer_id
 AND o.order_ts >= d.valid_from
 AND (o.order_ts < d.valid_to OR d.valid_to IS NULL)
WHERE o.customer_id IN (1, 2)
ORDER BY o.customer_id, o.order_ts;
```

<!-- result -->
| order_id | customer_id | order_date | city_at_order |
|---|---|---|---|
| 101 | 1 | 2024-01-10 | Bogota |
| 102 | 1 | 2024-01-25 | Bogota |
| 109 | 1 | 2024-03-07 | Medellin |
| 116 | 1 | 2024-05-03 | Bogota |
| 103 | 2 | 2024-01-28 | Medellin |
| 104 | 2 | 2024-02-03 | Cartagena |
| 114 | 2 | 2024-04-18 | Medellin |

*7 rows*
<!-- /result -->

In a warehouse you do this lookup **once, while loading**, and store `customer_sk` in the fact. Queries
then use a simple equality join and always see history correctly.

### 3.4 "As it was" and "as it is now" (type 6)

```sql run
SELECT customer_id, city,
       last_value(city) OVER (
         PARTITION BY customer_id ORDER BY valid_from
         ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
       ) AS current_city,
       valid_from, is_current
FROM dim_customer_scd2
ORDER BY customer_id, valid_from;
```

<!-- result -->
| customer_id | city | current_city | valid_from | is_current |
|---|---|---|---|---|
| 1 | Bogota | Bogota | 2024-01-01 | False |
| 1 | Medellin | Bogota | 2024-03-01 | False |
| 1 | Bogota | Bogota | 2024-05-01 | True |
| 2 | Medellin | Medellin | 2024-01-01 | False |
| 2 | Cartagena | Medellin | 2024-02-01 | False |
| 2 | Medellin | Medellin | 2024-04-01 | True |

*6 rows*
<!-- /result -->

Grouping by `city` gives sales where they happened; grouping by `current_city` gives sales by where the
customer lives today.

### 3.5 Check your dimension

Three properties must always hold. Each query returns no rows when it does:

```sql run
-- exactly one current row per customer
SELECT customer_id, count(*) FILTER (WHERE is_current) AS current_rows
FROM dim_customer_scd2
GROUP BY customer_id
HAVING count(*) FILTER (WHERE is_current) <> 1;
```

<!-- result -->
| customer_id | current_rows |
|---|---|

*0 rows*
<!-- /result -->

```sql run
-- no overlapping versions
SELECT a.customer_id, a.valid_from, b.valid_from AS overlaps_with
FROM dim_customer_scd2 a
JOIN dim_customer_scd2 b
  ON a.customer_id = b.customer_id AND a.customer_sk < b.customer_sk
 AND b.valid_from < coalesce(a.valid_to, DATE '9999-12-31')
 AND a.valid_from < coalesce(b.valid_to, DATE '9999-12-31');
```

<!-- result -->
| customer_id | valid_from | overlaps_with |
|---|---|---|

*0 rows*
<!-- /result -->

### 3.6 Late data

| Case | Example | Handling |
|---|---|---|
| late **fact** | a March order arrives in May | look up the version valid in March, not the current one |
| late **dimension** | an order for an unknown customer | inferred member or key `-1`, fixed later |
| late **change** | you learn today that the move happened a month ago | split the affected version and repoint facts loaded since |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `BETWEEN valid_from AND valid_to` | a fact on the boundary matches two versions | half open: `>=` and `<` |
| comparing with `<>` | changes to or from NULL are missed | `IS DISTINCT FROM` (Spark: `<=>`) |
| type 2 on every column | a new row for every meaningless change | pick the tracked attributes |
| joining facts to `is_current` | history is rewritten in every report | point-in-time lookup at load time |
| non idempotent load | a rerun adds duplicate versions | insert only when a tracked value differs |

## 5. Recap

- Type 1 overwrites, type 2 adds a version, type 6 carries both views.
- Half-open intervals; one current row; no overlaps: test all three.
- Look up the surrogate key at load time, using the event's own timestamp.

## 6. Interview questions

1. Explain SCD types 1, 2 and 3 with one example.
2. How do you implement SCD2 so that running the job twice changes nothing?
3. Finance wants revenue by the segment at the time of sale, marketing by the current segment. One model?

<details><summary>Answers</summary>

1. A customer changes city: type 1 overwrites it, type 2 adds a row with a new surrogate key and validity
   dates, type 3 adds a `previous_city` column.
2. Compare each incoming row with the **current** version on the tracked columns, NULL-safe. Only when
   they differ, close the current row and insert the new one, in one `MERGE` (module 05).
3. Type 2 plus the current value (type 6), or a type 2 dimension joined once on the surrogate key and
   once on the business key with `is_current`.
</details>

## 7. Practice

`exercises/hard/h01_scd_types.sql`, `h02_point_in_time_fact.sql`, `h03_late_arriving.sql`.
