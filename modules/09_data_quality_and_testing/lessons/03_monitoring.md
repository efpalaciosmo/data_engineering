# Lesson 3 · Reconciliation, monitoring and incidents

**Time:** 2 h · **You will be able to:** detect missing, late and unusual data, and handle a data incident.

---

## 1. Why this matters

Row rules cannot see what is **not there**. A file that never arrived passes every expectation.

## 2. The idea

Monitor four things: **did it run**, **is the data fresh**, **is there as much as usual**, **does it
still look the same**. Alert on what someone must act on; record the rest.

## 3. Step by step

### 3.1 Reconcile with the source
Compare control totals on both sides: rows, a sum of money, the number of distinct keys.

```sql run
WITH source(day, amount) AS (VALUES (1, 100), (1, 50), (2, 70), (3, 20)),
     target(day, amount) AS (VALUES (1, 100), (1, 50), (2, 70), (2, 70)),
     s AS (SELECT day, count(*) AS n, sum(amount) AS total FROM source GROUP BY day),
     t AS (SELECT day, count(*) AS n, sum(amount) AS total FROM target GROUP BY day)
SELECT day, s.n AS source_rows, t.n AS target_rows, s.total AS source_total, t.total AS target_total
FROM s FULL JOIN t USING (day)
WHERE s.n IS DISTINCT FROM t.n OR s.total IS DISTINCT FROM t.total
ORDER BY day;
```

<!-- result -->
| day | source_rows | target_rows | source_total | target_total |
|---|---|---|---|---|
| 2 | 1 | 2 | 70 | 140 |
| 3 | 1 | NULL | 20 | NULL |

*2 rows*
<!-- /result -->

Day 2 was loaded twice and day 3 never: the two classic failures, found by one query.

### 3.2 Volume anomalies
Compare each day with the recent **median**, which one strange day does not distort, and compare with
the same weekday when there is a weekly cycle.

```sql run
WITH daily(day, n) AS (
  VALUES (1, 1000), (2, 1040), (3, 990), (4, 1010), (5, 1025), (6, 12), (7, 1005), (8, 2100)),
base AS (
  SELECT day, n, median(n) OVER (ORDER BY day ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) AS usual
  FROM daily)
SELECT day, n, usual, round(n / usual, 2) AS ratio
FROM base WHERE n / usual NOT BETWEEN 0.5 AND 1.5 ORDER BY day;
```

<!-- result -->
| day | n | usual | ratio |
|---|---|---|---|
| 6 | 12 | 1010.0 | 0.01 |
| 8 | 2100 | 1005.0 | 2.09 |

*2 rows*
<!-- /result -->

### 3.3 Freshness
```sql
SELECT max(loaded_at) AS newest,
       timestampdiff(HOUR, max(loaded_at), current_timestamp()) AS age_hours
FROM main.silver.orders;     -- alert when age_hours > 26 for a daily table
```
Measure the age of the **data**, not whether the job succeeded: a job can succeed on empty input.

### 3.4 What the platforms give you
| Need | Databricks | Fabric / Azure |
|---|---|---|
| run status and duration | Jobs UI, `system.lakeflow` tables | Monitoring hub, ADF monitor |
| alerts | job notifications, SQL alerts | pipeline alerts, Activator, Azure Monitor |
| quality metrics | pipeline event log, data quality monitoring (freshness, completeness, profiles) | workspace monitoring (queried with KQL) |
| logs for search | system tables, diagnostic logs | Log Analytics |

### 3.5 When something is wrong
1. **Stop the spread:** pause downstream jobs, warn consumers.
2. **Scope it:** which tables, which dates? Lineage answers who consumed them.
3. **Recover:** restore or reprocess the affected partitions (Delta time travel helps).
4. **Prevent:** add the check that would have caught it, and a test that reproduces the cause.

Write down the four answers. "Tell me about a data incident you handled" is a standard interview
question.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| alerting on everything | alert only where someone will act |
| only job-failure alerts | add freshness and volume |
| fixed thresholds on seasonal data | compare with the same weekday |
| fixing rows by hand in production | fix the code, reprocess |

## 5. Recap
- Reconcile totals, watch freshness and volume, alert on what is actionable.
- After an incident, add the check that was missing.

## 6. Check yourself
1. A job succeeded and the table did not change. Which monitor catches it?
2. Why the median rather than the mean?

<details><summary>Answers</summary>

1. Freshness (and volume).
2. One extreme day would move the mean and hide the next anomaly.
</details>

## 7. Practice
`profile` in [the exercises](../exercises/quality.py). Then add a reconciliation and a freshness check
to [project 1](../../../projects/p1_batch_medallion/README.md).
