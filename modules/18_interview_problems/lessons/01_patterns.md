# Lesson 1 · The patterns behind interview questions

<!-- seed: modules/18_interview_problems/data/interview.sql -->

**Time:** 2 h · **You will be able to:** recognise which of a few patterns a coding question is, and write it in SQL and PySpark without looking it up.

---

## 1. Why this matters

Most SQL and PySpark questions in data engineering interviews are variations of a handful of patterns
on small schemas: employees, logins, trips, friends, transactions. Recognise the pattern and the query
follows.

## 2. The idea

| The question says | Pattern | Tool |
|---|---|---|
| "second highest", "top 3 per" | ranking per group | `dense_rank`, `row_number` |
| "latest per", "remove duplicates" | keep one row per key | `row_number() = 1` |
| "consecutive days", "streak" | gaps and islands | date minus `row_number` |
| "session", "after 30 minutes of inactivity" | flag then running sum | `lag`, `sum` over window |
| "rate", "share of" | conditional aggregation | `avg(CASE ...)` |
| "never", "without" | anti join | `NOT EXISTS`, `left_anti` |
| "compared with last month" | previous row | `lag` |
| "manager", "friend of friend" | self join | aliases |

## 3. Step by step

### 3.1 Before writing anything

Say these out loud: what is the grain of each table, can the key repeat, what about ties and NULLs, and
what should an empty group return. Half of the interview score is here.

### 3.2 Ranking with ties

```sql run
SELECT emp_name, salary,
       row_number() OVER w AS row_number,
       rank()       OVER w AS rank,
       dense_rank() OVER w AS dense_rank
FROM employees
WHERE dept_id = 1
WINDOW w AS (ORDER BY salary DESC)
ORDER BY salary DESC, emp_name;
```

<!-- result -->
| emp_name | salary | row_number | rank | dense_rank |
|---|---|---|---|---|
| Rosa | 180 | 1 | 1 | 1 |
| Diego | 150 | 2 | 2 | 2 |
| Elena | 150 | 3 | 2 | 2 |
| Felipe | 120 | 4 | 4 | 3 |
| Gina | 110 | 5 | 5 | 4 |

*5 rows*
<!-- /result -->

"Top 3 salaries" means `dense_rank`. "Exactly 3 employees" means `row_number` with a tie breaker.

### 3.3 Gaps and islands

Number the days of a user. In a streak, both the date and the number grow by one, so their difference is
constant.

```sql run
WITH days AS (SELECT DISTINCT login_date FROM logins WHERE user_id = 1)
SELECT login_date,
       row_number() OVER (ORDER BY login_date) AS n,
       login_date - CAST(row_number() OVER (ORDER BY login_date) AS INTEGER) AS island
FROM days
ORDER BY login_date;
```

<!-- result -->
| login_date | n | island |
|---|---|---|
| 2024-03-01 | 1 | 2024-02-29 |
| 2024-03-02 | 2 | 2024-02-29 |
| 2024-03-03 | 3 | 2024-02-29 |
| 2024-03-07 | 4 | 2024-03-03 |

*4 rows*
<!-- /result -->

Group by `user_id, island` and every streak is one row. Without the `DISTINCT`, two logins on one day
break the arithmetic.

### 3.4 The same pattern in PySpark

```python
w = Window.partitionBy("user_id").orderBy("login_date")
(logins.distinct()
 .withColumn("island", F.date_sub("login_date", F.row_number().over(w)))
 .groupBy("user_id", "island")
 .agg(F.count("*").alias("days")))
```

| SQL | PySpark |
|---|---|
| `OVER (PARTITION BY a ORDER BY b)` | `.over(Window.partitionBy("a").orderBy("b"))` |
| `SELECT DISTINCT` / keep one per key | `.distinct()` / `.dropDuplicates(["k"])` |
| `NOT EXISTS` | `join(other, "k", "left_anti")` |
| `EXISTS` | `join(other, "k", "left_semi")` |
| `avg(CASE WHEN x THEN 1 ELSE 0 END)` | `F.avg(F.when(x, 1).otherwise(0))` |
| `HAVING` | `.where()` after `.agg()` |

`dropDuplicates` keeps an arbitrary row. When *which* row matters, use `row_number` with an order.

### 3.5 Questions they ask after your query

| Follow-up | Good answer |
|---|---|
| "It runs on a billion rows, now what?" | filter and project early, broadcast the small side, check skew |
| "Window over the whole table?" | it moves everything to one task; partition it or aggregate first |
| "`count(DISTINCT)` is slow" | approximate with `approx_count_distinct` (HyperLogLog) when exactness is not needed |
| "How would you test it?" | a tiny input with ties, duplicates, NULLs and an empty group |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `LIMIT 1 OFFSET 1` for second highest | wrong with ties | `max` below the max, or `dense_rank` |
| `NOT IN` with a NULL in the list | returns nothing | `NOT EXISTS` |
| integer division for a rate | 0 | multiply by `1.0` |
| filtering a `LEFT JOIN` in `WHERE` | becomes an inner join | filter in `ON` |

## 5. Recap

- Name the pattern, then the grain, ties and NULLs.
- Write it in SQL, then translate: windows, semi and anti joins, conditional aggregates.
- Finish with scale and testing.

## 6. Check yourself

1. Which function for "top 2 products per category, ties included"?
2. Why does gaps and islands need distinct days?
3. How do you keep the latest record per customer in PySpark?

<details><summary>Answers</summary>

1. `dense_rank()` partitioned by category, filtered to `<= 2`.
2. A repeated day advances `row_number` but not the date, so the difference changes inside a streak.
3. `row_number()` over a window by customer ordered by the timestamp descending, then keep 1.
</details>

## 7. Practice

Every exercise of this module, once in SQL and once in `exercises/pyspark_questions.py`. Time yourself:
10 minutes for easy, 20 for medium, 30 for hard.
