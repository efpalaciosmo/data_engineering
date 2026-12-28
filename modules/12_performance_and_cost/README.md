# Module 12 · Performance tuning and cost

> **Goal:** read a Spark plan and the Spark UI, find the real bottleneck (shuffle, skew, spill,
> small files, bad joins), fix it, and translate the fix into money saved. Also: how compute
> choices and capacity units drive the bill on Databricks and Fabric.

**Time:** ~10 h · **Runs locally** (exercises) + Spark UI at http://localhost:4040.

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [Spark performance](lessons/01_spark_performance.md) | 3 h | plans, joins, skew, partitions, caching, UDFs |
| 2 | [Table layout and cost](lessons/02_layout_and_cost.md) | 2.5 h | clustering, DBUs, capacities, saying it in money |

## 2. Exercises (`exercises/perf.py`)
1. `join_strategy(df)` – parse a physical plan and report the join type.
2. `skew_report(df, key, top)` – rows per key and a skew ratio (max / median).
3. `salted_join(big, small, key, salt_buckets)` – same result as an inner join, skew spread out.
4. `write_with_target_files(df, path, n_files)` – control output file count.

Experiment: run `python -m de_course.spark` style scripts with `spark.sql.adaptive.enabled` on/off
and compare the Spark UI. Write down what you saw in `notes.md` (it becomes interview material).

## 3. Resources
- [Spark performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html) · [Spark UI guide](https://spark.apache.org/docs/latest/web-ui.html)
- [Azure Databricks: optimization recommendations](https://learn.microsoft.com/azure/databricks/optimizations/) · [Query profile](https://learn.microsoft.com/azure/databricks/sql/user/queries/query-profile) · [Cost optimization best practices](https://learn.microsoft.com/azure/databricks/lakehouse-architecture/cost-optimization/best-practices)
- [Fabric capacity metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app) · [Fabric Spark compute](https://learn.microsoft.com/fabric/data-engineering/spark-compute)
- *Learning Spark* 2nd ed., ch. 7 · *Spark: The Definitive Guide*, ch. 19

## 4. Certification mapping
DP-750: Spark UI/DAG/query profile, OPTIMIZE/VACUUM, cluster sizing, cost. DP-700 "Monitor and
optimize": Spark, warehouse, eventstream and query performance. Databricks Pro §5 (cost & performance 15%).
