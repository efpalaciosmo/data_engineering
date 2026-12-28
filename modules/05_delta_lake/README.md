# Module 05 · Delta Lake and the lakehouse

> **Goal:** understand the table format both Databricks *and* Microsoft Fabric are built on, and
> master its write patterns: MERGE upserts, SCD Type 2, time travel, change data feed, schema
> evolution and file maintenance. Delta is the single most tested topic across DP-700, DP-750 and
> both Databricks exams.

**Time:** ~12 h (week 2 of the 8-week plan) · **Engine:** JVM Spark with `delta-spark` (Java 17 or 21).
Use the course container, which has it all: `make box`.

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [The transaction log](lessons/01_transaction_log.md) | 2 h | explain ACID on files, history, time travel |
| 2 | [Writes and MERGE](lessons/02_writes_and_merge.md) | 2.5 h | schema evolution, upserts, CDC, idempotent loads, constraints |
| 3 | [SCD2 and the change data feed](lessons/03_scd2_and_change_data_feed.md) | 2.5 h | SCD type 2 in one MERGE, incremental processing |
| 4 | [Performance and maintenance](lessons/04_performance_and_maintenance.md) | 2.5 h | OPTIMIZE, VACUUM, liquid clustering, deletion vectors |

## Exercises (19 functions, graded by tests)

| Level | File | Functions |
|---|---|---|
| **Easy** | [`exercises/easy.py`](exercises/easy.py) | `write_table` · `latest_version` · `restore_version` · `delete_rows` · `raise_prices` |
| **Medium** | [`exercises/medium.py`](exercises/medium.py) | `merge_latest` · `apply_cdc` · `replace_day` · `add_check` · `create_clustered` |
| **Hard** | [`exercises/delta_ops.py`](exercises/delta_ops.py) | `upsert` · `scd2_merge` · `read_version` · `enable_cdf` · `changes_between` · `append_with_schema_evolution` · `compact` · `operations_history` · `gold_from_changes` |

```bash
make box                                               # enter the container, then:
uv run pytest modules/05_delta_lake                    # everything
uv run pytest modules/05_delta_lake -k scd2            # one exercise
DE_TARGET=solutions uv run pytest modules/05_delta_lake   # the reference solutions
```

After the tests pass, open a table folder and read the JSON files in `_delta_log/`. Being able to
explain what you see there is a strong interview signal.

## 3. Resources
- [Delta Lake documentation](https://docs.delta.io/latest/index.html) (Quickstart, Table batch reads and writes, Table utility commands, Change data feed)
- *Delta Lake: The Definitive Guide* (O'Reilly, 2024), ch. 2–3, 5–6, 10
- [Azure Databricks: Delta Lake](https://learn.microsoft.com/azure/databricks/delta/) · [Liquid clustering](https://learn.microsoft.com/azure/databricks/delta/clustering)
- [Fabric: Delta Lake table optimization and V-Order](https://learn.microsoft.com/fabric/data-engineering/delta-optimization-and-v-order)

## 4. Certification mapping
DP-750: table formats, managed vs external, liquid clustering vs Z-order, temporal tables, MERGE,
OPTIMIZE/VACUUM. DP-700: "optimize a Lakehouse table". Databricks Associate §3, §6, §7; Pro §5 (deletion
vectors, liquid clustering, CDF), §9 (table layout).
