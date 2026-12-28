# Module 01 · SQL for data engineering

> **Goal:** write the SQL that real pipelines and data engineering interviews need, from clean
> filters to deduplication, windows, SCD2, MERGE and incremental loads. You already know
> `SELECT ... JOIN ... GROUP BY`; this module makes it reliable and fast to write.

**When:** week 1 of the 8-week plan · **Time:** about 14 h (9 lessons + 30 exercises)
**Engine:** DuckDB (runs locally, zero setup). The same SQL runs on Databricks SQL with small changes;
lesson 9 lists them, and T-SQL for Fabric too.

## How to study this module

1. Read a lesson **with the examples open in DuckDB**. Every example shows the real output it
   produces, so you can check your understanding before running it. Then change something and rerun.
2. Answer the "Check yourself" questions without looking. Open the answers only after.
3. Do the lesson's exercises **without AI**. Run `make test-sql` (or `uv run pytest modules/01_sql_for_data_engineering -k e03`
   for one exercise). Each failing test tells you which row or column differs.
4. Stuck for 20 minutes? Reread the lesson section, then look at the solution in `solutions/`,
   close it, and write it again from memory the next day.
5. Keep [cheatsheet.md](cheatsheet.md) open; it's the one page to review before an interview.

Run the examples yourself:

```bash
duckdb                                   # or: python -c "import duckdb; ..." / the DuckDB extension in VS Code
.read modules/01_sql_for_data_engineering/data/retail.sql
SELECT * FROM orders LIMIT 5;
```

## The dataset

A small retail company, designed so that every classic mistake shows up: customers without emails,
an order with two payments (fan-out), an inactive product never sold, a customer with no orders,
messy names and emails, refunds stored as text, clickstream events and monthly snapshots.
See [data/retail.sql](data/retail.sql); it's short, read it once.

`customers` · `products` · `stores` · `orders` · `order_items` · `payments` · `newsletter_subscribers` ·
`web_events` · `raw_refunds` · `customer_snapshots`

## Lessons

| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [SELECT, filters, CASE and NULLs](lessons/01_select_filter_nulls.md) | 1.5 h | filter and label rows, reason about NULL |
| 2 | [Aggregation](lessons/02_aggregation.md) | 1.5 h | GROUP BY, HAVING, conditional aggregation, pivots |
| 3 | [Joins and grain](lessons/03_joins.md) | 2 h | pick the join, avoid fan-out, anti joins |
| 4 | [Subqueries, CTEs, set operations](lessons/04_subqueries_ctes_sets.md) | 1 h | build queries in named steps, diff tables |
| 5 | [Windows I: ranking and dedup](lessons/05_window_ranking.md) | 1.5 h | top-N per group, latest record per key |
| 6 | [Windows II: frames, LAG, LEAD](lessons/06_window_frames_lag.md) | 1.5 h | running totals, moving averages, growth |
| 7 | [Dates, strings, safe casting](lessons/07_dates_strings_casting.md) | 1.5 h | clean raw text, quarantine bad rows, date spines |
| 8 | [Data engineering patterns](lessons/08_data_engineering_patterns.md) | 2.5 h | streaks, sessions, SCD2, PIT joins, MERGE, incremental |
| 9 | [Performance and dialects](lessons/09_performance_and_dialects.md) | 1.5 h | explain slow queries; DuckDB vs Databricks vs T-SQL |

## Exercises (30, graded by tests)

Open the file, read the header (task, output columns, order), replace the placeholder query.

| Level | Exercises | Lessons |
|---|---|---|
| **Easy** (10) | `e01_filter_sort` · `e02_missing_values` · `e03_price_bands` · `e04_count_variants` · `e05_countries_having` · `e06_revenue_by_category` · `e07_customers_without_orders` · `e08_top_customers` · `e09_emails_not_subscribed` · `e10_orders_by_month_status` | 1–4 |
| **Medium** (10) | `m01_order_totals_no_fanout` · `m02_orders_above_customer_avg` · `m03_category_share` · `m04_top_products_per_category` · `m05_month_over_month` · `m06_clean_refunds` · `m07_days_between_orders` · `m08_email_domains` · `m09_daily_orders_spine` · `m10_pivot_store_status` | 2–7 |
| **Hard** (10) | `h01_latest_record` · `h02_running_and_moving` · `h03_gaps_and_islands` · `h04_sessionize` · `h05_point_in_time_join` · `h06_reconcile` · `h07_scd2_from_snapshots` · `h08_session_funnel` · `h09_cohort_retention` · `h10_median_order_value` | 5–9 |

Easy, medium and h07–h10 run on the course dataset and must match the reference output exactly.
h01–h06 use small tables that their tests create, with tricky rows (ties, duplicates, NULLs, boundaries).

Goal for the week: all easy and medium green, and at least 6 hard. Redo the hard ones a week later
in a timed session (15 minutes each), the way an interview runs.

## Extra practice

- [DataLemur](https://datalemur.com/) and [LeetCode SQL 50](https://leetcode.com/studyplan/top-sql-50/):
  2 problems a day during weeks 1 to 4 of the plan, timed.
- [DuckDB window functions](https://duckdb.org/docs/sql/functions/window_functions) ·
  [Databricks SQL language reference](https://learn.microsoft.com/azure/databricks/sql/language-manual/) ·
  [T-SQL surface area in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/tsql-surface-area)
- *Mining of Massive Datasets* ([mmds.org](http://www.mmds.org/)), chapter 2.3 (relational algebra on
  MapReduce): read it after lesson 9 to see why joins and group-bys need shuffles.

## Certification mapping

- **Databricks DE Associate / DP-750:** filtering, grouping, joins, set operations, pivot, dedup,
  window functions, `MERGE`/`INSERT`/append loads, SCD handling.
- **DP-700 (Fabric):** transform data with SQL; handle duplicate, missing and late-arriving data;
  Lakehouse SQL endpoint vs Warehouse; T-SQL `MERGE`.
