# Lesson 7 · Cleaning data: dates, strings, safe casting and date spines

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 1.5 h · **You will be able to:** turn messy text into typed, trustworthy columns without
crashing the pipeline, bucket timestamps, normalize strings for joins, and build a calendar table that
fills the gaps in your data.

---

## 1. Why this matters

Bronze data arrives as text: amounts with commas, dates like "yesterday", emails in mixed case with
spaces. The silver layer's job is to make it typed and clean. One bad value must not fail a nightly
job that processes millions of good ones, and it must not disappear silently either.

## 2. The idea

1. **Normalize** text (trim, lower, remove symbols).
2. **Cast safely**: `try_cast` returns NULL instead of an error.
3. **Quarantine** what failed, so someone can look at it, and keep the good rows moving.

## 3. Step by step

### 3.1 Casting: CAST vs TRY_CAST

```sql run
SELECT CAST('80.00' AS DECIMAL(10,2)) AS ok;
```

<!-- result -->
| ok |
|---|
| 80.00 |

*1 row*
<!-- /result -->

```sql run
SELECT CAST('N/A' AS DECIMAL(10,2)) AS boom;    -- one bad value fails the whole query
```

<!-- result -->
```text
Error: Conversion Error: Could not convert string "N/A" to DECIMAL(10,2)
```
<!-- /result -->

```sql run
SELECT refund_id, amount_text,
       try_cast(amount_text AS DECIMAL(10,2))                               AS naive,
       try_cast(replace(trim(amount_text), ',', '') AS DECIMAL(10,2))       AS cleaned
FROM raw_refunds
ORDER BY refund_id;
```

<!-- result -->
| refund_id | amount_text | naive | cleaned |
|---|---|---|---|
| 1 | 80.00 | 80.00 | 80.00 |
| 2 | 75 | 75.00 | 75.00 |
| 3 | N/A | NULL | NULL |
| 4 | 1,000 | NULL | 1000.00 |
| 5 |  30.50  | 30.50 | 30.50 |
| 6 | 12.00 | 12.00 | 12.00 |
| 7 | 20.00 | 20.00 | 20.00 |

*7 rows*
<!-- /result -->

`' 30.50 '` needs `trim`, and `'1,000'` needs the thousands separator removed. Be careful with that:
in Colombia and much of Europe `1.000,50` means one thousand, so know the source's locale before
"fixing" separators.

On Databricks, Spark 4 has ANSI mode on: `CAST('N/A' AS INT)` raises an error, exactly like above.
Use `try_cast` there too. In T-SQL it's `TRY_CAST` / `TRY_CONVERT`.

### 3.2 Quarantine instead of dropping

Split rows into good and bad with the same cleaning expression, so nothing vanishes:

```sql run
WITH parsed AS (
  SELECT r.*,
         try_cast(replace(trim(amount_text), ',', '') AS DECIMAL(10,2)) AS amount,
         try_cast(refunded_on AS DATE)                                  AS refund_date
  FROM raw_refunds r
)
SELECT refund_id, amount_text, refunded_on,
       CASE
         WHEN amount IS NULL      THEN 'bad amount'
         WHEN refund_date IS NULL THEN 'bad date'
         ELSE 'ok'
       END AS check_result
FROM parsed
ORDER BY refund_id;
```

<!-- result -->
| refund_id | amount_text | refunded_on | check_result |
|---|---|---|---|
| 1 | 80.00 | 2024-03-10 | ok |
| 2 | 75 | 2024-04-09 | ok |
| 3 | N/A | 2024-04-12 | bad amount |
| 4 | 1,000 | 2024-05-10 | ok |
| 5 |  30.50  | 2024-05-25 | ok |
| 6 | 12.00 | yesterday | bad date |
| 7 | 20.00 | 2024-05-28 | ok |

*7 rows*
<!-- /result -->

In a pipeline, rows with `check_result = 'ok'` go to silver, the rest go to a quarantine table with
the reason and the load time. Lakeflow Declarative Pipelines does the same with *expectations*
(`@dp.expect_or_drop`), which you'll use in module 07.

Also check **referential integrity**: refund 6 points to order 999, which doesn't exist. A
`LEFT JOIN orders ... WHERE o.order_id IS NULL` finds those orphans.

### 3.3 Dates and timestamps

```sql run
SELECT order_id, order_ts,
       order_ts::DATE                      AS day,         -- CAST(order_ts AS DATE)
       date_trunc('month', order_ts)::DATE AS month,
       extract(dow FROM order_ts)          AS weekday,     -- 0 = Sunday in DuckDB
       strftime(order_ts, '%Y-%m')         AS year_month   -- Spark: date_format(order_ts, 'yyyy-MM')
FROM orders
ORDER BY order_id
LIMIT 4;
```

<!-- result -->
| order_id | order_ts | day | month | weekday | year_month |
|---|---|---|---|---|---|
| 101 | 2024-01-10 09:15:00 | 2024-01-10 | 2024-01-01 | 3 | 2024-01 |
| 102 | 2024-01-25 18:40:00 | 2024-01-25 | 2024-01-01 | 4 | 2024-01 |
| 103 | 2024-01-28 11:05:00 | 2024-01-28 | 2024-01-01 | 0 | 2024-01 |
| 104 | 2024-02-03 14:20:00 | 2024-02-03 | 2024-02-01 | 6 | 2024-02 |

*4 rows*
<!-- /result -->

Date arithmetic:

```sql run
SELECT DATE '2024-01-31' + INTERVAL 1 MONTH              AS plus_a_month,   -- end of Feb, not Mar 2
       date_diff('day', DATE '2024-02-01', DATE '2024-03-01') AS days_in_feb,
       last_day(DATE '2024-02-10')                        AS month_end;
```

<!-- result -->
| plus_a_month | days_in_feb | month_end |
|---|---|---|
| 2024-02-29 00:00:00 | 29 | 2024-02-29 |

*1 row*
<!-- /result -->

Parsing text dates with an explicit format, and safely:

```sql run
SELECT s, try_strptime(s, '%d/%m/%Y')::DATE AS parsed
FROM (VALUES ('31/01/2024'), ('2024-01-31'), ('yesterday')) AS t(s);
```

<!-- result -->
| s | parsed |
|---|---|
| 31/01/2024 | 2024-01-31 |
| 2024-01-31 | NULL |
| yesterday | NULL |

*3 rows*
<!-- /result -->

Time zones, in one paragraph: store timestamps in **UTC**, convert to local time only for reporting,
and know whether your column is `TIMESTAMP` (no zone) or `TIMESTAMP WITH TIME ZONE`. Bogotá is UTC-5
with no daylight saving, but your sources (and US/EU teams) may not be. "Daily revenue" in UTC and in
Bogotá time are different numbers for orders after 19:00 local time.

### 3.4 Strings: normalize before you join or group

```sql run
SELECT customer_id, name, email,
       trim(name)                                AS name_trimmed,  -- Spark/T-SQL also: initcap() for "Camila Rojas"
       lower(trim(email))                        AS email_clean,
       split_part(lower(email), '@', 2)          AS email_domain,  -- Spark: split(email,'@')[1]
       length(name)                              AS len
FROM customers
WHERE customer_id IN (1, 8)
ORDER BY customer_id;
```

<!-- result -->
| customer_id | name | email | name_trimmed | email_clean | email_domain | len |
|---|---|---|---|---|---|---|
| 1 | Ana Gomez | ana@mail.com | Ana Gomez | ana@mail.com | mail.com | 9 |
| 8 |  camila  rojas | CAMILA@Mail.com | camila  rojas | camila@mail.com | mail.com | 14 |

*2 rows*
<!-- /result -->

Customer 8 (`' camila  rojas'`, `'CAMILA@Mail.com'`) would never match `camila@mail.com` in the
newsletter list without normalization:

```sql run
SELECT c.customer_id, c.email, n.email AS newsletter_email
FROM customers c
JOIN newsletter_subscribers n
  ON lower(trim(c.email)) = lower(trim(n.email))
ORDER BY c.customer_id;
```

<!-- result -->
| customer_id | email | newsletter_email |
|---|---|---|
| 1 | ana@mail.com | ana@mail.com |
| 4 | john@mail.com | john@mail.com |
| 8 | CAMILA@Mail.com | camila@mail.com |

*3 rows*
<!-- /result -->

Regular expressions for everything else (`regexp_extract` returns an empty string, not NULL, when
nothing matches in DuckDB and Spark):

```sql run
SELECT s,
       regexp_replace(s, '\s+', ' ', 'g')         AS one_space,      -- collapse repeated spaces
       regexp_matches(s, '^[^@\s]+@[^@\s]+\.\w+$') AS looks_like_email,
       regexp_extract(s, '(\d+)', 1)              AS first_number
FROM (VALUES ('camila  rojas'), ('ana@mail.com'), ('order 1234 late')) AS t(s);
```

<!-- result -->
| s | one_space | looks_like_email | first_number |
|---|---|---|---|
| camila  rojas | camila rojas | False |  |
| ana@mail.com | ana@mail.com | True |  |
| order 1234 late | order 1234 late | False | 1234 |

*3 rows*
<!-- /result -->

### 3.5 Date spines: fill the missing days

Aggregations only have rows for days that had data. Reports and moving averages usually need
**every** day. Generate a calendar and left join to it:

```sql run
WITH spine AS (
  SELECT d::DATE AS day
  FROM generate_series(DATE '2024-03-01', DATE '2024-03-10', INTERVAL 1 DAY) AS t(d)
),
daily AS (
  SELECT order_ts::DATE AS day, count(*) AS orders
  FROM orders
  GROUP BY 1
)
SELECT s.day, coalesce(d.orders, 0) AS orders
FROM spine s
LEFT JOIN daily d USING (day)
ORDER BY s.day;
```

<!-- result -->
| day | orders |
|---|---|
| 2024-03-01 | 0 |
| 2024-03-02 | 1 |
| 2024-03-03 | 0 |
| 2024-03-04 | 0 |
| 2024-03-05 | 1 |
| 2024-03-06 | 0 |
| 2024-03-07 | 1 |
| 2024-03-08 | 0 |
| 2024-03-09 | 0 |
| 2024-03-10 | 0 |

*10 rows*
<!-- /result -->

| Engine | Generate the days |
|---|---|
| DuckDB / PostgreSQL | `generate_series(start, end, INTERVAL 1 DAY)` |
| Spark SQL / Databricks | `explode(sequence(DATE'2024-03-01', DATE'2024-03-10', INTERVAL 1 DAY))` |
| T-SQL / Fabric warehouse | `GENERATE_SERIES(0, 9)` + `DATEADD(day, value, @start)` (SQL Server 2022+), or a calendar table |

Most teams keep a permanent `dim_date` table (module 03) with one row per day and columns such as
`is_weekend`, `fiscal_quarter` and `is_holiday_co`.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `CAST` on raw text | one bad row fails the whole job | `try_cast` + quarantine |
| dropping rows that fail to parse | data loss nobody notices | keep them, with the reason |
| comparing `order_ts = '2024-03-07'` | misses every order after midnight | `order_ts::DATE = DATE '2024-03-07'` or a half-open range `>= d AND < d + 1` |
| `BETWEEN '2024-03-01' AND '2024-03-31'` on timestamps | misses March 31 after 00:00 | half-open range `< DATE '2024-04-01'` |
| joining on raw emails or names | silent non-matches | `lower(trim(...))`, or a normalized key column |
| assuming the server's time zone | daily totals shift by hours | store UTC, convert explicitly |

## 5. Recap

- Normalize, then `try_cast`, then quarantine what failed.
- Truncate timestamps to the grain you report on; use half-open ranges for filters.
- Normalize strings before joining or grouping on them.
- A date spine + `LEFT JOIN` + `coalesce(…, 0)` gives one row per day.

## 6. Check yourself

1. Why is `WHERE order_ts BETWEEN '2024-03-01' AND '2024-03-31'` wrong?
2. What does `try_cast('1,000' AS INT)` return, and why?
3. Name two places a failed parse can go other than "deleted".

<details><summary>Answers</summary>

1. `'2024-03-31'` means midnight at the start of March 31, so orders later that day are excluded.
   Use `order_ts >= '2024-03-01' AND order_ts < '2024-04-01'`.
2. NULL: the comma is not a valid digit. Remove the separator first, knowing the source's locale.
3. A quarantine (dead-letter) table with the reason, or a column that flags the row while keeping it.
   Lakeflow expectations can also warn and keep the row.
</details>

## 7. Practice

`exercises/medium/m06_clean_refunds.sql`, `m08_email_domains.sql`, `m09_daily_orders_spine.sql`.
