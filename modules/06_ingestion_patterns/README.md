# Module 06 · Ingestion patterns: batch, incremental, CDC

> **Goal:** move data from sources into the lakehouse correctly *and repeatably*: full vs
> incremental loads, high-watermark extraction, file-arrival ingestion (Auto Loader's idea, built
> with plain Structured Streaming), and applying change data capture with deletes and ordering.

**Time:** ~10 h · **Runs locally.**

## 1. Theory

### 1.1 The questions to ask about every source
1. **Shape:** files (CSV/JSON/Parquet), database tables, APIs, event streams?
2. **Volume and velocity:** GB/day? events/s? Does it need minutes or hours of latency?
3. **Change detection:** can you tell what changed? (modified timestamp, increasing id, CDC log, nothing)
4. **Deletes:** do deleted source rows need to disappear downstream? (hard deletes are invisible to
   watermark queries; only CDC or full snapshots see them)
5. **Late/out-of-order data:** can an older change arrive after a newer one?
6. **Replays:** what happens if the same batch arrives twice? (the answer must be "nothing")

### 1.2 Load strategies
| Strategy | How | Pros | Cons |
|---|---|---|---|
| Full snapshot | reload everything, overwrite | simple, sees deletes | expensive, slow at scale |
| Snapshot diff | full extract, compare with previous | sees deletes without CDC | still extracts everything |
| High watermark | `WHERE updated_at > last_max` | cheap | misses hard deletes; clock/commit-order skew; needs an index |
| File-based incremental | process only files not seen before | natural for landing zones | must track state (a checkpoint) |
| CDC | read the DB transaction log (Debezium, SQL Server CDC, Lakeflow Connect, Fabric mirroring) | sees every change incl. deletes, low latency | more infrastructure |

**Watermark gotcha:** a transaction that started before your extraction but committed after it can
carry an `updated_at` *lower* than the max you saw. Mitigate with an overlap window
(`> last_max - interval '5 minutes'`) plus an idempotent MERGE downstream.

### 1.3 Idempotency and exactly-once
Exactly-once *end-to-end* = at-least-once delivery + idempotent writes. Ways to get idempotent writes:
MERGE by key, overwrite a deterministic partition (`replaceWhere`), Delta's `txnAppId`/`txnVersion`
for streaming `foreachBatch`, or a checkpoint that records which inputs were committed.

### 1.4 Auto Loader and its equivalents
Databricks **Auto Loader** (`cloudFiles`) incrementally discovers new files in cloud storage, tracks
them in a RocksDB checkpoint, infers and evolves schema (`cloudFiles.schemaLocation`,
`schemaEvolutionMode`), and rescues bad columns into `_rescued_data`. Run it with
`trigger(availableNow=True)` for "incremental batch". Alternatives: `COPY INTO` (idempotent SQL,
good for thousands of files), Lakeflow Connect (managed connectors to SaaS and databases), and in
Fabric: pipelines Copy activity, Copy job (incremental copy), Dataflow Gen2, shortcuts (no copy at
all) and mirroring (near-real-time replica of Azure SQL, Cosmos DB, Snowflake, etc.).

Locally, plain Structured Streaming with a file source + checkpoint gives you the same "process each
file once" semantics, which is what exercise 1 builds.

### 1.5 Applying CDC
CDC records look like `(op, key, cols..., seq)`, `op ∈ {I, U, D}`, `seq` = log sequence number.
Rules: (1) within a batch, keep only the **latest** change per key (by `seq`); (2) never let an older
change overwrite a newer one already in the target (compare `seq`); (3) a delete removes the row (or
sets a soft-delete flag). On Databricks, `AUTO CDC ... SEQUENCE BY ... APPLY AS DELETE WHEN` in
Lakeflow pipelines does all of this, including SCD2 (`STORED AS SCD TYPE 2`).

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
