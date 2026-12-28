# Lesson 4 · Modeling in the lakehouse, and the design interview

<!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

**Time:** 2 h · **You will be able to:** say what belongs in bronze, silver and gold, argue for or against a wide table or Data Vault, choose a physical layout, and answer "design a data model for X" in a structured way.

---

## 1. Why this matters

In Databricks and Fabric you model in layers, on Delta tables, and someone pays for every scan. Design
interviews test whether you can turn a vague product into tables, and defend the trade-offs.

## 2. The idea: medallion layers

| Layer | Contents | Model | Contract |
|---|---|---|---|
| **bronze** | raw data as received, plus ingestion time and source file | the source's shape | append only, replayable |
| **silver** | typed, deduplicated, conformed, with history | entities, close to 3NF | one row per business key (and version) |
| **gold** | what the business reads | star schemas and aggregates | named metrics, documented grain |

The layers are a convention. What matters is that each one has a clear contract and that gold can be
rebuilt from the layers below it.

## 3. Step by step

### 3.1 Bronze to silver to gold on one table

```sql run
-- silver: typed and cleaned, bad rows kept apart instead of dropped silently
WITH typed AS (
  SELECT refund_id, order_id,
         try_cast(replace(trim(amount_text), ',', '') AS DECIMAL(10,2)) AS amount,
         try_cast(refunded_on AS DATE) AS refunded_on
  FROM raw_refunds
)
SELECT count(*) FILTER (WHERE amount IS NOT NULL AND refunded_on IS NOT NULL) AS silver_rows,
       count(*) FILTER (WHERE amount IS NULL OR refunded_on IS NULL) AS quarantined_rows
FROM typed;
```

<!-- result -->
| silver_rows | quarantined_rows |
|---|---|
| 5 | 2 |

*1 row*
<!-- /result -->

### 3.2 Star, one big table, or Data Vault?

| Style | Good at | Weak at | Choose it for |
|---|---|---|---|
| **star** | BI tools, reuse, clear metrics | some joins | the default for gold |
| **one big table** | one dashboard or ML feature set, no joins | duplication, costly to change an attribute | a single, stable consumer |
| **Data Vault** (hubs, links, satellites) | many changing sources, full audit, parallel loads | many joins, hard to query | large regulated integration layers, with a star on top |

```sql run
-- One big table: convenient, and every attribute is now repeated on every row
CREATE VIEW obt_sales AS
SELECT o.order_id, o.order_ts, c.name AS customer, c.country, p.name AS product, p.category,
       i.quantity * i.unit_price * (1 - i.discount) AS net_amount
FROM order_items i
JOIN orders o USING (order_id)
JOIN customers c USING (customer_id)
JOIN products p USING (product_id)
WHERE o.status = 'completed';

SELECT category, sum(net_amount) AS revenue FROM obt_sales GROUP BY category ORDER BY revenue DESC;
```

<!-- result -->
| category | revenue |
|---|---|
| Electronics | 4230.00 |
| Furniture | 970.00 |
| Grocery | 250.00 |

*3 rows*
<!-- /result -->

### 3.3 Physical design

| Decision | Guidance |
|---|---|
| file format | Delta: transactions, MERGE, time travel (module 05) |
| clustering | **liquid clustering** on the columns you filter by; change them later without rewriting everything |
| partitioning | only for very large tables, on low-cardinality columns such as date |
| file size | avoid thousands of tiny files: run `OPTIMIZE` |
| Fabric | V-Order helps Direct Lake and the SQL endpoint read faster |
| metrics | define once: Power BI semantic model (Fabric), Unity Catalog metric views (Databricks) |

### 3.4 The design interview, in seven moves

Say each step out loud. Interviewers grade the reasoning more than the final diagram.

1. **Questions first.** Who reads this and what will they ask? How fresh must it be? Volume per day?
2. **Business processes.** List the events (verbs).
3. **Grain** of each fact, one sentence each.
4. **Dimensions**, and which attributes need history.
5. **Draw** the star. Name the keys.
6. **Pipeline:** sources, bronze, silver, gold; how reruns and late data behave.
7. **Trade-offs:** what you left out, what breaks at 100 times the volume.

### 3.5 Worked example: a ride-hailing app

*Questions:* trips and revenue per city and hour, driver earnings, cancellation rate. Freshness: hourly.
Volume: 2 million trips a day.

| Fact | Grain | Type | Measures |
|---|---|---|---|
| `fact_trip` | one row per trip request | accumulating snapshot | fare, distance, seconds to pickup, seconds on trip |
| `fact_payment` | one row per payment attempt | transaction | amount, tip |
| `fact_driver_day` | one row per driver per day | periodic snapshot | online hours, trips, earnings |

*Dimensions:* `dim_date`, `dim_time`, `dim_driver` (type 2: vehicle, city), `dim_rider`, `dim_zone`.

*Choices to say out loud:* cancelled requests stay in `fact_trip` with a status, or the cancellation rate
cannot be computed. Pickup and drop-off zones are the same dimension used twice (**role playing**).
Cluster `fact_trip` by date and city. Late GPS events update the trip's row by `trip_id`.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| drawing tables before asking questions | the model answers the wrong thing | start with consumers and freshness |
| silver already aggregated | gold cannot answer a new question | keep silver at the source grain |
| partitioning by a high-cardinality column | millions of small files | liquid clustering |
| metrics redefined in each dashboard | numbers disagree | a semantic layer |

## 5. Recap

- Bronze replays, silver is trusted entities, gold is what people read.
- Star by default; wide tables and Data Vault for specific reasons you can state.
- Cluster on filter columns; partition rarely.
- Design interviews: questions, processes, grain, dimensions, pipeline, trade-offs.

## 6. Interview questions

1. What is the difference between silver and gold?
2. When is one big table a good idea?
3. Design the model for a music streaming service (plays, subscriptions, artists).

<details><summary>Answers</summary>

1. Silver holds cleaned entities at source grain for reuse; gold is shaped for specific questions.
2. One consumer, stable attributes, read speed matters more than maintenance.
3. Compare with the seven moves. A strong answer has `fact_play` (one row per play, with seconds listened),
   a subscription snapshot or type 2 dimension, a bridge for songs with several artists, and says how plays
   sent twice by offline phones are deduplicated.
</details>

## 7. Practice

`exercises/hard/h04_payment_bridge.sql`, `exercises/build_star.sql`, and the three scenarios in
`exercises/design_notes.md`.
