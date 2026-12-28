# Module 06 · Ingestion patterns: batch, incremental, CDC

> **Goal:** move data from sources into the lakehouse correctly *and repeatably*: full vs
> incremental loads, high-watermark extraction, file-arrival ingestion (Auto Loader's idea, built
> with plain Structured Streaming), and applying change data capture with deletes and ordering.

**Time:** ~10 h · **Runs locally.**

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · Incremental loads and idempotency](lessons/01_incremental_loads.md) | full, watermark, late rows, deletes | 2 h |
| [2 · Files and schema](lessons/02_files_and_schema.md) | once per file, quarantine, evolution, Auto Loader, `COPY INTO` | 2.5 h |
| [3 · Change data capture](lessons/03_change_data_capture.md) | deduplicate, merge, replays, `AUTO CDC` | 2.5 h |

**Before building a connector, ask of every source:** how much data and how fast it grows; how changes
are marked; whether rows are deleted; how late data can arrive; what the schema contract is; what the
source can bear; who owns it and whom to call.

## 2. Exercises (`exercises/ingest.py`)
1. `ingest_new_files(spark, source_dir, target_path, checkpoint_dir, schema)` – JSON files → Delta,
   each file processed once; adds `_ingested_at` and `_source_file`. Rerun = no duplicates.
2. `extract_incremental(conn, table, watermark_col, last_watermark)` – sqlite source, returns rows and
   the new watermark.
3. `apply_cdc(spark, target_path, changes, key, seq_col)` – I/U/D with ordering rules.

## 3. Resources
- [Auto Loader](https://learn.microsoft.com/azure/databricks/ingestion/cloud-object-storage/auto-loader/) · [COPY INTO](https://learn.microsoft.com/azure/databricks/ingestion/cloud-object-storage/copy-into/) · [Lakeflow Connect](https://learn.microsoft.com/azure/databricks/ingestion/lakeflow-connect/)
- [AUTO CDC APIs](https://learn.microsoft.com/azure/databricks/ldp/cdc)
- [Fabric: choose a data movement strategy](https://learn.microsoft.com/fabric/data-factory/decision-guide-data-movement) · [Mirroring](https://learn.microsoft.com/fabric/mirroring/overview)
- *Fundamentals of Data Engineering* (Reis & Housley), ch. 5 and 7
- [Debezium architecture](https://debezium.io/documentation/reference/stable/architecture.html)

## 4. Certification mapping
DP-750 "Ingest data": Lakeflow Connect, notebooks, COPY INTO, CDC, Spark Structured Streaming, Auto
Loader, ADF. DP-700 "Ingest and transform data": full vs incremental loads, choosing pipeline/Dataflow
Gen2/notebook, shortcuts, mirroring. Databricks Associate §2 (Auto Loader, COPY INTO, Lakeflow Connect).
