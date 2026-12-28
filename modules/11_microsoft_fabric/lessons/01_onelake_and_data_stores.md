# Lesson 1 · OneLake, workspaces and choosing a data store

**Time:** 2.5 h · **You will be able to:** explain what Fabric is built on, pick the right store for a requirement, and bring data in without copying it.

---

## 1. Why this matters

"Which store would you use and why?" is the most frequent Fabric question, in DP-700 and at work. It
has a short answer once you see that every store writes the same file format to the same lake.

## 2. The idea

Fabric is one SaaS platform over one lake, **OneLake**.

```text
tenant                       one OneLake for the whole organisation
└── domain                   business grouping: Sales, Finance (optional)
    └── workspace            permissions, Git, capacity assignment
        └── item             lakehouse, warehouse, eventhouse, pipeline, notebook, semantic model
            └── Tables/      Delta (Parquet + _delta_log)
            └── Files/       anything (lakehouse only)
```

- **OneLake** speaks the ADLS Gen2 API, so a path looks like
  `abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<lakehouse>.Lakehouse/Tables/orders`.
- Tables are **Delta**. Spark, T-SQL and Power BI read the same files; nothing is exported between them.
- You pay for a **capacity** (F SKUs, measured in capacity units, CU). Every workload draws from it.
- **One writer engine per item:** a lakehouse is written by Spark, a warehouse by T-SQL. Every
  engine can read both.

## 3. Step by step

### 3.1 The four stores

| | Lakehouse | Warehouse | Eventhouse (KQL database) | SQL database |
|---|---|---|---|---|
| written with | Spark, pipelines, Dataflow Gen2 | T-SQL, pipelines, Dataflow Gen2 | Eventstream, ingestion, KQL | T-SQL from applications |
| read with | Spark; T-SQL (read only) | T-SQL | KQL; a T-SQL subset | T-SQL |
| data | files and tables, any shape | tables | events, logs, time series | rows of an application |
| transactions | one table | several tables | append oriented | OLTP |
| pick it when | engineering in code, medallion | a SQL team, star schema, stored procedures | seconds of latency, very high volume, time analysis | an app needs a database |

Decide with three questions, in this order:

1. **Is it events arriving continuously that people query within seconds?** Eventhouse.
2. **Is it an operational application (point reads and writes)?** SQL database (mirrored to OneLake automatically).
3. **Otherwise, who builds it?** Python or mixed data: Lakehouse. T-SQL with multi-table
   transactions: Warehouse.

A common design uses both: a lakehouse for bronze and silver, a warehouse (or a lakehouse) for gold.

### 3.2 The SQL analytics endpoint

Every lakehouse gets a **SQL analytics endpoint**: T-SQL over its Delta tables. You can create
views, functions and security there, but you cannot `INSERT` or `UPDATE`. After Spark writes a
table, the endpoint picks up the metadata asynchronously; a "table is missing" or stale result
right after a load is that delay.

### 3.3 Bringing data in without building a copy

| | Shortcut | Mirroring |
|---|---|---|
| what it is | a pointer to data stored elsewhere | a continuously updated replica in OneLake |
| copies data | no | yes (database mirroring) |
| sources | OneLake, ADLS Gen2, Blob, S3, GCS, Dataverse, others | Azure SQL, Cosmos DB, Snowflake, PostgreSQL, others; Databricks Unity Catalog mirrors metadata only |
| freshness | what the source has now | near real time |
| deletes | the source's | replicated |
| pick it when | files or Delta already exist in a lake | a database must be queryable without loading the database itself |

Three kinds of mirroring: **database** (replicates the data), **metadata** (synchronises catalog
entries that point at the source through shortcuts) and **open mirroring** (your application writes
change files to a landing zone and Fabric merges them).

A shortcut under `Tables/` shows up as a table only if it points to a Delta folder; put other files
under `Files/`. Who can read through it depends on the shortcut: with OneLake to OneLake
passthrough the caller's own permissions apply; external sources use the stored connection's.

### 3.4 Direct Lake

A semantic model in **Direct Lake** mode loads columns straight from the Delta files into memory:
no import refresh, and no query translation as in DirectQuery. It works well when the gold tables
have few, large files with large row groups. See the V-Order discussion in
[lesson 2](02_ingest_and_transform.md#35-files-v-order-and-maintenance).

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| copying data that already sits in ADLS | double storage, two truths | shortcut it |
| expecting `INSERT` on the SQL analytics endpoint | error: it is read only | write with Spark, or use a warehouse |
| reading right after a Spark load through SQL | old rows | wait for, or refresh, the metadata sync |
| one workspace for dev and prod | no safe place to test, broad access | one workspace per environment |
| warehouse for raw JSON | fighting the engine | land it in a lakehouse `Files/` |

## 5. Recap

- One lake, Delta everywhere, one writer engine per item.
- Lakehouse for code and files, Warehouse for T-SQL, Eventhouse for events, SQL database for apps.
- Shortcut: point. Mirroring: replicate. Both avoid writing an ingestion pipeline.

## 6. Check yourself

1. Analysts need to query 2 TB of Parquet in ADLS Gen2 today, and the data is not Delta. What do you do?
2. A team writes T-SQL and must update two tables atomically. Lakehouse or warehouse?
3. An Azure SQL Database must appear in Fabric within a minute or so, deletes included, without ETL.

<details><summary>Answers</summary>

1. Shortcut the folder under `Files/`, read it with Spark, and write Delta tables only for what
   needs SQL or Power BI. A shortcut under `Tables/` would need Delta.
2. Warehouse: multi-table transactions, and they know T-SQL.
3. Database mirroring.
</details>

## 7. Practice

[Lab 01](../labs/lab01_lakehouse_medallion.md) steps 1, 2 and 4. Read the
[decision guide](https://learn.microsoft.com/fabric/fundamentals/decision-guide-data-store).
