# Lesson 2 · Ingest and transform: pipelines, dataflows, notebooks

**Time:** 3 h · **You will be able to:** choose the tool for a load, orchestrate notebooks with parameters, and keep lakehouse tables healthy.

---

## 1. Why this matters

Fabric offers five ways to move the same row. Exams and interviews test whether you choose for a
reason: volume, who maintains it, how changes are detected, and how fresh it must be.

## 2. The idea

```text
move      Copy job · pipeline Copy activity · Eventstream · mirroring / shortcuts (no ETL)
transform Dataflow Gen2 (Power Query) · notebook (Spark) · T-SQL · KQL
orchestrate  pipeline (or an Apache Airflow job)
```

## 3. Step by step

### 3.1 Which tool

| You need | Use | Because |
|---|---|---|
| copy tables on a schedule, incremental, nothing else | **Copy job** | tracks the watermark (or reads CDC) for you |
| many sources, parameters, branches, retries | **pipeline** with Copy activities | full orchestration |
| low-code cleaning by an analyst, small or medium data | **Dataflow Gen2** | Power Query, many connectors |
| large volume, complex logic, tests, libraries | **notebook** | Spark code |
| the data is already in the warehouse | **T-SQL** (CTAS, `MERGE`, stored procedure) | no movement |
| events | **Eventstream** ([lesson 4](04_real_time_intelligence.md)) | streaming |

**Copy job incremental:** with **CDC** enabled on the source it captures inserts, updates and
deletes and can write SCD type 1 or 2; with a **watermark column** it sees inserts and updates only.

**Dataflow Gen2** things to know: the **output destination** (lakehouse, warehouse, Azure SQL, KQL
and others), **staging** (land first, then transform with the warehouse engine), **fast copy** (bulk
path for large simple loads), **incremental refresh**, and **query folding**: steps the source can
execute are pushed to it. The first step that does not fold pulls all rows into the mashup engine;
put filters before it.

### 3.2 Pipelines

They are Data Factory pipelines: everything in [module 17](../../17_data_factory/) applies
(expressions, `ForEach`, watermarks, error paths). Differences worth knowing:

- **Connections** replace linked services; there are no dataset objects.
- Activities for Fabric items: Notebook, Spark job definition, Dataflow, Stored procedure, Script,
  Copy job, Invoke pipeline, Teams and Office 365 Outlook.
- **Triggers:** schedules, and event triggers (a file arrives in storage, a job finishes).
- Values per environment come from a **variable library**: `@pipeline().libraryVariables.source_path`.
- CDC is Copy job or mirroring, not a mapping data flow (Fabric has no mapping data flows).

### 3.3 Notebooks

```python
# Parameter cell (mark it in the UI): the pipeline's base parameters overwrite these values.
run_date = "2027-01-05"
mode = "incremental"
```

```python
from delta.tables import DeltaTable
from pyspark.sql import functions as F

updates = (spark.read.table("bronze_orders")
           .where(F.col("ingest_date") == run_date)
           .dropDuplicates(["order_id"]))

(DeltaTable.forName(spark, "silver_orders").alias("t")
    .merge(updates.alias("s"), "t.order_id = s.order_id")
    .whenMatchedUpdateAll(condition="s.updated_at > t.updated_at")
    .whenNotMatchedInsertAll()
    .execute())
```

`notebookutils` (formerly `mssparkutils`):

```python
notebookutils.fs.ls("Files/landing")
secret = notebookutils.credentials.getSecret("https://<vault>.vault.azure.net/", "sql-password")
notebookutils.notebook.run("nb_silver", 600, {"run_date": run_date})
notebookutils.notebook.runMultiple(["nb_dim_customer", "nb_dim_product"])   # in parallel, one session
notebookutils.notebook.exit("rows=120")                                     # value back to the pipeline
```

### 3.4 Spark settings

- **Starter pools** start in seconds; **custom pools** fix node size and autoscale.
- An **environment** item holds the runtime version, libraries, Spark properties and compute. A
  workspace can have a default one.
- **High concurrency** lets notebooks of the same user share a session: less waiting, less cost.
- **Resource profiles** tune Spark for the workload. New workspaces use `writeHeavy`.

### 3.5 Files, V-Order and maintenance

**V-Order** is a Parquet layout that makes reads faster for the SQL and Power BI engines and makes
writes slower. It is **off by default** in new workspaces (`writeHeavy`). Turn it on where the
tables are read a lot by Direct Lake:

```python
spark.conf.set("spark.fabric.resourceProfile", "readHeavyForPBI")   # gold layer jobs
```

```sql
OPTIMIZE gold_daily_sales VORDER;                 -- compact small files and apply V-Order
OPTIMIZE silver_orders ZORDER BY (customer_id);   -- cluster for selective filters
VACUUM silver_orders RETAIN 168 HOURS;            -- delete files no version needs
```

The mechanics of compaction, clustering and vacuum are the same as in
[module 05 lesson 4](../../05_delta_lake/lessons/04_performance_and_maintenance.md).

### 3.6 Loading patterns

| Pattern | Watermark | Sees deletes | Write |
|---|---|---|---|
| full reload | none | yes | overwrite |
| incremental by column | `updated_at` | no | `MERGE` |
| change data capture | log position | yes | `MERGE` with delete |
| late arriving facts | load time, not event time | no | `MERGE`, or rewrite the affected days |

For a star schema: load dimensions first, look up surrogate keys, then facts
([module 03](../../03_data_modeling/lessons/02_building_a_star.md)). Give facts whose dimension has
not arrived an "unknown" key and fix them when it does.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Dataflow Gen2 for hundreds of millions of rows with complex joins | slow and expensive | notebook |
| a non-folding step before the filter | the whole table is downloaded | filter first |
| one notebook activity per table in sequence | a new session each time | high concurrency, `runMultiple` |
| V-Order on every bronze table | slower ingestion, no benefit | only read-heavy layers |
| secrets typed in a notebook | they end up in Git | Key Vault through `notebookutils.credentials` |

## 5. Recap

- Copy job for plain incremental copies, pipelines to orchestrate, notebooks for real logic,
  Dataflow Gen2 for low code.
- Parameter cell plus base parameters makes a notebook reusable.
- V-Order is a choice per workload, not a default to rely on.

## 6. Check yourself

1. A nightly load of 40 on-premises tables driven by a control table. Which tool, and what else is needed?
2. A Copy job in watermark mode: rows deleted at the source remain. Why, and what are the options?
3. Direct Lake reports on a gold table are slow and the table has 20 000 small files.

<details><summary>Answers</summary>

1. A pipeline with Lookup, ForEach and Copy, plus an on-premises data gateway for the connection.
2. A watermark only sees rows that still exist. Enable CDC, use mirroring, or compare keys with a periodic full load.
3. `OPTIMIZE ... VORDER`, make the job write fewer files (`readHeavyForPBI`), and vacuum later.
</details>

## 7. Practice

[Lab 01](../labs/lab01_lakehouse_medallion.md) and [lab 02](../labs/lab02_pipelines_and_dataflows.md).
