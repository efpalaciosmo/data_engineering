# Module 05 · Delta Lake and the lakehouse

> **Goal:** understand the table format both Databricks *and* Microsoft Fabric are built on, and
> master its write patterns: MERGE upserts, SCD Type 2, time travel, change data feed, schema
> evolution and file maintenance. Delta is the single most tested topic across DP-700, DP-750 and
> both Databricks exams.

**Time:** ~12 h · **Runs locally** with `delta-spark`.

## 1. Theory

### 1.1 Why a table format?
A data lake is just files (Parquet). Files alone give you no transactions: a failed job leaves half a
dataset, two writers corrupt each other, readers see partial writes, and "update one row" means
rewriting everything by hand. A **table format** (Delta Lake, Apache Iceberg, Apache Hudi) adds a
**transaction log** on top of Parquet files.

### 1.2 How Delta works
```
my_table/
  part-0000-....parquet          <- data files (immutable)
  _delta_log/
    00000000000000000000.json    <- commit 0: add file A, add file B, schema, protocol
    00000000000000000001.json    <- commit 1: remove file A, add file C (an UPDATE)
    00000000000000000010.checkpoint.parquet   <- periodic snapshot of the log
```
- The table state at version *n* = replay of actions in commits 0..n (from the latest checkpoint).
- Files are never modified in place. UPDATE/DELETE/MERGE rewrite affected files (or, with
  **deletion vectors**, just mark deleted rows) and commit `remove` + `add` actions atomically.
- **ACID** through optimistic concurrency control: writers read version *n*, write new files, then try
  to commit version *n+1*; if someone else committed first and the changes conflict, the commit fails
  and is retried or raises a `ConcurrentModificationException`.
- Readers get **snapshot isolation**: they read a consistent version, never a partial write.

### 1.3 Features you must know cold
| Feature | What | Gotcha |
|---|---|---|
| Schema enforcement | writes with mismatched schema fail | this is a feature: bad data stops at the door |
| Schema evolution | `mergeSchema` / `ALTER TABLE ADD COLUMNS` / auto-merge in MERGE | evolve deliberately, not by accident |
| Time travel | `VERSION AS OF n`, `TIMESTAMP AS OF t`, `RESTORE` | only as far back as files still exist (see VACUUM) |
| MERGE | upsert/delete in one atomic statement | source must have ≤1 row per key or MERGE fails |
| Change Data Feed | row-level inserts/updates/deletes between versions | enable *before* you need it (`delta.enableChangeDataFeed`) |
| OPTIMIZE | compacts small files into ~1 GB files | small files are the #1 lakehouse performance killer |
| Z-ORDER | co-locates data on columns for data skipping | legacy; prefer liquid clustering |
| Liquid clustering | `CLUSTER BY (cols)` / `CLUSTER BY AUTO`, incremental, changeable keys | replaces partitioning + Z-order for most tables |
| VACUUM | deletes unreferenced files older than retention (default 7 days) | breaks time travel beyond retention |
| Deletion vectors | soft-delete rows without rewriting files | faster DML; OPTIMIZE/REORG purges later |
| Predictive optimization | Databricks runs OPTIMIZE/VACUUM/ANALYZE for managed tables | Databricks UC managed tables only |

**Data skipping:** Delta stores min/max statistics per file for the first columns (32 by default).
A filter like `WHERE order_date = '2024-01-01'` skips files whose range excludes it. Clustering makes
the ranges tight so skipping actually works.

### 1.4 Managed vs external tables
In Unity Catalog a **managed** table's storage and lifecycle belong to UC (dropping deletes data after a
retention window; eligible for predictive optimization). An **external** table points to a path you
manage. Default to managed unless another engine must own the files. In Fabric, Lakehouse tables in
`Tables/` are managed Delta tables in OneLake; `Files/` is unmanaged.

### 1.5 Delta in Fabric and interop
Fabric stores every Lakehouse/Warehouse table as Delta Parquet in OneLake, optionally with **V-Order**
(a write-time sort/encoding that speeds up Power BI Direct Lake and the SQL endpoint). Iceberg interop:
Delta UniForm / Iceberg reads in Databricks, and OneLake table format virtualization in Fabric.

### 1.6 SCD Type 2 with MERGE (the classic interview question)
MERGE can either update or insert a source row, not both. For a *changed* key you need to **close** the
current row *and* **insert** the new version. The trick: build a staged source that contains each
update **twice** for changed keys, once with `merge_key = key` (matches and closes the current row) and
once with `merge_key = NULL` (never matches, so it is inserted as the new current row).

## 2. Exercises (`exercises/delta_ops.py`)
```bash
pytest modules/05_delta_lake -q
```
1. `upsert` – create-or-merge by key.
2. `scd2_merge` – SCD Type 2, idempotent on rerun.
3. `read_version` – time travel.
4. `enable_cdf` + `changes_between` – change data feed.
5. `append_with_schema_evolution` – add a column safely.
6. `compact` – OPTIMIZE and measure file counts.
7. `operations_history` – read `DESCRIBE HISTORY`.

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
