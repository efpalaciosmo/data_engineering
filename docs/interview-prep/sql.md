# SQL interview questions

1. **ROW_NUMBER vs RANK vs DENSE_RANK?**
<details><summary>Answer</summary>
For ties on the ordering: ROW_NUMBER gives unique numbers (arbitrary among ties unless you add a tiebreaker), RANK gives ties the same number and skips (1,1,3), DENSE_RANK gives the same number without gaps (1,1,2). Use ROW_NUMBER for dedup ("latest record per key"), DENSE_RANK for "top N distinct values".
</details>

2. **Find the latest row per customer.**
<details><summary>Answer</summary>

```sql
SELECT * FROM t
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, id DESC) = 1;
```
Without QUALIFY, wrap it in a subquery. Mention the tiebreaker and NULL ordering.
</details>

3. **Why does `WHERE col <> 'x'` drop NULL rows?**
<details><summary>Answer</summary>
Three-valued logic: NULL <> 'x' is UNKNOWN, and WHERE keeps only TRUE. Use `col IS DISTINCT FROM 'x'` or `COALESCE`. Same trap with `NOT IN (subquery containing NULL)`, which returns no rows; prefer NOT EXISTS.
</details>

4. **A LEFT JOIN returns fewer rows than the left table. How?**
<details><summary>Answer</summary>
A filter on the right table in WHERE turns it into an inner join (NULLs fail the predicate). Move the condition into ON. (It can return *more* rows when the right key is not unique: fan-out.)
</details>

5. **Consecutive login days (gaps and islands).**
<details><summary>Answer</summary>
`date - ROW_NUMBER() OVER (PARTITION BY user ORDER BY date)` is constant within a run of consecutive dates; group by user and that value, count, filter ≥ N. Deduplicate dates first.
</details>

6. **Running total and 7-day moving average.**
<details><summary>Answer</summary>
`SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`; moving average with `RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW` if dates can be missing (ROWS would count rows, not days).
</details>

7. **COUNT(*) vs COUNT(col) vs COUNT(DISTINCT col)?**
<details><summary>Answer</summary>
All rows; non-null values of col; distinct non-null values. COUNT(DISTINCT) is expensive at scale (full shuffle); approx_count_distinct (HyperLogLog) when ~2% error is fine.
</details>

8. **How do you reconcile two tables?**
<details><summary>Answer</summary>
Counts and sums by a grain (day), then a FULL OUTER JOIN on key with `IS DISTINCT FROM` per column to list missing on each side and mismatches; hash whole rows to compare wide tables cheaply.
</details>

9. **A query got slow. What do you look at?**
<details><summary>Answer</summary>
The plan (EXPLAIN / query profile): full scans vs pruning, join order and strategy, row estimates vs actuals (stale statistics), spills, skew. Then data changes (volume growth, small files), then concurrency.
</details>

10. **Write a pivot of revenue by month columns.**
<details><summary>Answer</summary>
Conditional aggregation works everywhere: `SUM(CASE WHEN month = 1 THEN amount END) AS jan, ...` grouped by the row key; or PIVOT in Spark SQL / T-SQL.
</details>
