# Lesson 2 · Building a star schema: keys, date dimension and fact types

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 2 h · **You will be able to:** build dimensions with surrogate keys and an unknown member, generate a date dimension, choose between the fact table types and aggregate each measure correctly.

---

## 1. Why this matters

A star schema is what the gold layer usually is, and what Power BI (Direct Lake in Fabric) and
Databricks SQL are optimized to query. Interviewers check the details: keys, history, additivity.

## 2. The idea

A dimension row is identified by a **surrogate key**, a meaningless integer the warehouse owns. The
source identifier stays as a normal column, the **business key** (or natural key).

| Why not use the source id as the key? |
|---|
| two sources can use the same id for different customers |
| keeping history needs several rows per source id (lesson 3) |
| sources reuse or change ids |
| you need a row for "unknown", which no source has |

## 3. Step by step

### 3.1 A dimension with an unknown member

```sql setup
CREATE TABLE dim_customer AS
SELECT row_number() OVER (ORDER BY customer_id) AS customer_key,
       customer_id, trim(name) AS name, coalesce(city, 'Unknown') AS city, country
FROM customers
UNION ALL
SELECT -1, NULL, 'Unknown', 'Unknown', 'Unknown';
```

```sql run
SELECT * FROM dim_customer WHERE customer_key <= 3 ORDER BY customer_key;
```

<!-- result -->
| customer_key | customer_id | name | city | country |
|---|---|---|---|---|
| -1 | NULL | Unknown | Unknown | Unknown |
| 1 | 1 | Ana Gomez | Bogota | CO |
| 2 | 2 | Luis Perez | Medellin | CO |
| 3 | 3 | Marta Diaz | Cali | CO |

*4 rows*
<!-- /result -->

The row `-1` means a fact whose customer is missing still joins, and still counts in totals. With an
inner join and no unknown member, that revenue silently disappears from reports.

`row_number()` is fine for a full rebuild. For incremental loads keys must never change: use an
identity column (`GENERATED ALWAYS AS IDENTITY` in Delta) or a hash of the business key.

### 3.2 The date dimension

Dates get their own table so that "fiscal quarter", "holiday" or "weekend" are columns, not formulas
repeated in every report. Generate one row per day with no gaps:

```sql setup
CREATE TABLE dim_date AS
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
       CAST(d AS DATE) AS date,
       monthname(d) AS month_name,
       quarter(d) AS quarter,
       isodow(d) IN (6, 7) AS is_weekend
FROM generate_series(DATE '2024-01-01', DATE '2024-12-31', INTERVAL 1 DAY) AS t(d);
```

```sql run
SELECT count(*) AS days, min(date) AS first_day, max(date) AS last_day FROM dim_date;
```

<!-- result -->
| days | first_day | last_day |
|---|---|---|
| 366 | 2024-01-01 | 2024-12-31 |

*1 row*
<!-- /result -->

A readable integer key such as `20240310` is the one common exception to "surrogate keys are
meaningless": it makes partition filters and debugging easy.

### 3.3 The fact table: look up keys while loading

```sql setup
CREATE TABLE fact_sales AS
SELECT o.order_id, i.product_id,
       CAST(strftime(o.order_ts, '%Y%m%d') AS INTEGER) AS date_key,
       coalesce(c.customer_key, -1) AS customer_key,
       o.store_id, i.quantity,
       i.quantity * i.unit_price * (1 - i.discount) AS net_amount
FROM order_items i
JOIN orders o USING (order_id)
LEFT JOIN dim_customer c ON c.customer_id = o.customer_id
WHERE o.status = 'completed';
```

```sql run
SELECT d.month_name, c.country, sum(f.net_amount) AS revenue
FROM fact_sales f
JOIN dim_date d USING (date_key)
JOIN dim_customer c USING (customer_key)
WHERE c.country IN ('CO', 'US') AND d.quarter = 1
GROUP BY d.month_name, c.country
ORDER BY d.month_name, c.country;
```

<!-- result -->
| month_name | country | revenue |
|---|---|---|
| February | CO | 400.00 |
| February | US | 570.00 |
| January | CO | 980.00 |
| March | CO | 90.00 |
| March | US | 930.00 |

*5 rows*
<!-- /result -->

`order_id` stays in the fact table without a dimension of its own: a **degenerate dimension**.

### 3.4 Additivity: which measures can you sum?

| Kind | Example | Rule |
|---|---|---|
| additive | amount, quantity | sum across every dimension |
| semi-additive | account balance, stock on hand | sum across customers or products, **not across time** |
| non-additive | unit price, margin %, conversion rate | store numerator and denominator, divide after summing |

```sql run
-- The average of averages is not the average
SELECT round(avg(line_price), 2) AS avg_of_prices,
       round(sum(amount) / sum(quantity), 2) AS price_per_unit_sold
FROM (SELECT unit_price AS line_price, quantity, quantity * unit_price AS amount FROM order_items);
```

<!-- result -->
| avg_of_prices | price_per_unit_sold |
|---|---|
| 198.7 | 136.22 |

*1 row*
<!-- /result -->

### 3.5 Three kinds of fact table

| Kind | One row per | Updated? | Example question |
|---|---|---|---|
| **transaction** | event | never, append only | what did we sell? |
| **periodic snapshot** | entity and period | no, a new row each period | what was the stock every night? |
| **accumulating snapshot** | process instance | yes, as milestones happen | how long from order to delivery? |

A **factless fact** records that something happened with no measure (a student attended a class);
you count its rows.

### 3.6 Conformed dimensions and the bus matrix

A dimension shared by several fact tables, with the same keys and meaning, is **conformed**. It is what
lets you compare sales with support tickets per customer. The **bus matrix** plans them:

| process | date | customer | product | store |
|---|---|---|---|---|
| sales | x | x | x | x |
| payments | x | x | | |
| inventory snapshot | x | | x | x |

### 3.7 Many to many: bridge tables

An order paid by card **and** cash has two payment methods. Putting `method` on the sales fact would
duplicate lines. A **bridge table** holds one row per order and method with a weighting factor that
sums to 1, so allocated revenue still adds up to the real total.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| NULL foreign keys in the fact | rows vanish in inner joins | unknown member `-1` |
| surrogate keys regenerated on each load | old facts point to other customers | stable keys (identity or hash) |
| date table with only the dates that have sales | charts skip days | generate the full calendar |
| storing only a ratio | it cannot be re-aggregated | store its numerator and denominator |
| summing balances over a month | meaningless number | take the last value per period, or average |

## 5. Recap

- Surrogate key plus business key; an unknown member in every dimension.
- A full calendar table.
- Additive, semi-additive, non-additive: know which is which before summing.
- Transaction, periodic snapshot, accumulating snapshot.

## 6. Interview questions

1. Why surrogate keys?
2. A bank wants daily balances. Which fact type, and what may you sum?
3. A fact arrives before its customer exists in the dimension. What do you do?

<details><summary>Answers</summary>

1. Independence from source ids, several versions per business key for history, and an unknown member.
2. A periodic snapshot, one row per account per day. Balances sum across accounts for one day, not
   across days; use the closing or average balance over time.
3. Load it with the unknown key or create an **inferred member** (a placeholder row with the business
   key and no attributes) and fill it in when the customer arrives. Never drop the fact.
</details>

## 7. Practice

`exercises/easy/e02_dim_product.sql`, `exercises/easy/e03_dim_date.sql`,
`exercises/medium/m01_fact_sales.sql` to `m04_accumulating_snapshot.sql`.
