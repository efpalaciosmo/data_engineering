# Module 12 · Performance tuning and cost

> **Goal:** read a Spark plan and the Spark UI, find the real bottleneck (shuffle, skew, spill,
> small files, bad joins), fix it, and translate the fix into money saved. Also: how compute
> choices and capacity units drive the bill on Databricks and Fabric.

**Time:** ~10 h · **Runs locally** (exercises) + Spark UI at http://localhost:4040.

## 1. Theory

### 1.1 A diagnosis order that works
1. **Is it the right work?** Read the plan (`df.explain("formatted")`). Are filters pushed down? Are
   you reading columns/partitions you don't need? Are you exploding or cross-joining by accident?
2. **Where is time spent?** Spark UI → Jobs → Stages: longest stage, shuffle read/write size,
   **max vs median task time** (skew), spill (memory/disk), GC time. Databricks: query profile.
3. **Fix the biggest thing, then re-measure.**

### 1.2 Common problems and fixes
| Symptom | Cause | Fix |
|---|---|---|
| One task runs 50× longer | key skew | AQE skew join (`spark.sql.adaptive.skewJoin.enabled`), salting, isolate hot keys, broadcast the small side |
| Huge shuffle | wide join/agg on big data | filter and project early, aggregate before join, broadcast small tables (< ~10–100 MB), bucketing/clustering for repeated joins |
| Thousands of tiny files | over-partitioned writes, streaming | `OPTIMIZE`, optimized writes / auto compaction, `repartition` before write, liquid clustering |
| Slow reads with a selective filter | no data skipping | liquid clustering / Z-order on filter columns, collect stats on those columns |
| Spill to disk | partitions too large | more shuffle partitions (or AQE coalescing with a good advisory size), bigger memory per core |
| Python UDF slow | row-at-a-time serialization | built-in functions, pandas UDFs (Arrow) or SQL |
| Driver OOM | `collect()` / `toPandas()` on big data, huge broadcast | keep data distributed; limit; raise broadcast threshold only knowingly |

**Join strategies:** broadcast hash join (small side fits in memory; no shuffle of the big side),
shuffle hash join, sort-merge join (default for big–big), broadcast nested loop (non-equi; dangerous).
AQE can switch sort-merge → broadcast at runtime when a side turns out small.

### 1.3 Partitioning vs clustering
Hive-style partitioning (`partitionBy`) only for low-cardinality columns with ≥ ~1 GB per partition
(typically date for huge tables). Otherwise use **liquid clustering** (`CLUSTER BY`), which handles
high cardinality and can be changed later. Over-partitioning is a top cause of small files.

### 1.4 Cost
- **Databricks:** cost = DBUs × rate (by SKU: jobs, all-purpose, SQL, serverless) + cloud VMs for
  classic compute. Use job compute (not all-purpose) for scheduled work, serverless for spiky/short
  work, auto-termination, cluster policies, Photon where it pays, and budget policies/tags.
  Measure with `system.billing.usage` joined to `system.billing.list_prices`.
- **Fabric:** you pay for a **capacity** (F SKU, capacity units) regardless of use; workloads consume
  CU-seconds, smoothed over time; sustained overuse triggers throttling. Use the Capacity Metrics app,
  pause/resize capacities, Spark autoscale billing, starter pools vs custom pools, and avoid
  always-on Eventstreams/streams you don't need.
- Explain an optimization in money: "cut runtime from 40 to 12 minutes on 8 nodes, ~70% fewer DBUs
  for that job, about $X/month".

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
