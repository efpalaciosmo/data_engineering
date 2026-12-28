# Module 11 · Microsoft Fabric for data engineers (DP-700 core)

> **Goal:** be productive in Fabric at work and pass DP-700: OneLake, Lakehouse vs Warehouse vs
> Eventhouse, shortcuts and mirroring, Data Factory pipelines and Dataflow Gen2, Spark notebooks,
> Real-Time Intelligence with Eventstream and KQL, security, CI/CD and monitoring.

**Time:** ~20 h · **Runs on:** a Fabric trial capacity (60 days, see [docs/setup.md](../../docs/setup.md)) or your work tenant (use a sandbox workspace).

## 1. Theory

### 1.1 The mental model
- **Fabric** is a SaaS analytics platform on top of **OneLake**: one logical data lake per tenant
  (ADLS Gen2 underneath), organized as tenant → **domains** → **workspaces** → **items**.
- Everything tabular is stored as **Delta Parquet** in OneLake, so the Lakehouse SQL analytics
  endpoint, the Warehouse, Spark and Power BI Direct Lake all read the same files. No copies.
- You pay for **capacity** (F SKUs, capacity units); every workload draws from it (module 12).

### 1.2 Choosing the store (classic DP-700 question)
| | Lakehouse | Warehouse | Eventhouse (KQL DB) | SQL database |
|---|---|---|---|---|
| Write with | Spark (Py/Scala/SQL), Dataflow Gen2, pipelines | T-SQL (DML, multi-table transactions), pipelines, Dataflow Gen2 | Eventstream, ingestion, KQL | T-SQL OLTP |
| Read with | Spark, SQL analytics endpoint (read-only T-SQL) | T-SQL | KQL, T-SQL subset | T-SQL |
| Best for | data engineering, semi/unstructured + tables, medallion | SQL-first teams, star schemas, stored procs | time series, logs, telemetry, real-time | operational apps (mirrored to OneLake) |
| Files | `Tables/` (managed Delta) + `Files/` (anything) | tables only | tables (Delta copy available via OneLake availability) | mirrored |

### 1.3 Getting data in
| Tool | Use when | Notes |
|---|---|---|
| **Shortcuts** | data already in ADLS Gen2, S3, GCS, Dataverse, another OneLake item | no copy; respects source permissions (or delegated); table shortcuts must point to Delta |
| **Mirroring** | near-real-time replica of Azure SQL DB/MI, Cosmos DB, Snowflake, Databricks UC (catalog mirroring), Postgres, others | lands as Delta in OneLake, free storage up to a capacity-based limit |
| **Copy job** | simple bulk or incremental copy, no orchestration needed | watermark-based incremental copy built in |
| **Pipeline Copy activity** | orchestrated movement, many sources, parameterized | the ADF experience inside Fabric |
| **Dataflow Gen2** | low-code Power Query transformations, small–medium data | supports fast copy, staging, output destinations |
| **Notebooks (Spark)** | complex transformations, large data, code-first | starter pools start fast; custom pools/environment for libraries |
| **Eventstream** | streaming events (Event Hubs, IoT Hub, Kafka, CDC, custom app) | route to Eventhouse, Lakehouse, Activator, derived streams |

### 1.4 Spark in Fabric
Same PySpark you learned, plus: `notebookutils` (formerly `mssparkutils`) for files, secrets, running
other notebooks; **environments** (libraries, Spark properties); **V-Order** and optimize write
(enabled by default for many workloads; good for Direct Lake reads, small write cost);
high-concurrency sessions; workspace-level Spark settings (pools, runtime version); Livy API.
`saveAsTable("silver_orders")` writes to the default lakehouse's `Tables/`.

### 1.5 Warehouse (T-SQL)
Full DML, multi-table transactions, `COPY INTO` from storage, `CREATE TABLE AS SELECT`, stored
procedures, views, cross-database queries across warehouses and lakehouse SQL endpoints in the same
workspace, zero-copy table clones, time travel (`FOR TIMESTAMP AS OF`), statistics, and
**dynamic data masking**, row-level security, column-level security, object-level security.

### 1.6 Real-Time Intelligence
Eventstream (ingest/route/transform events) → **Eventhouse** (KQL databases; extreme ingestion and
time-series queries) → Real-Time Dashboards, **Activator** (alerts/actions), KQL querysets.
KQL is on DP-700: `where`, `project`, `extend`, `summarize ... by bin(ts, 5m)`, `join`, `make-series`,
`arg_max`, materialized views, update policies, and windowing in Eventstream (tumbling, hopping,
sliding, session, snapshot).

### 1.7 Security and governance
Workspace roles (Admin, Member, Contributor, Viewer), item permissions, **OneLake security** (data
access roles on folders/tables, row/column security for lakehouse data), SQL granular permissions,
RLS/CLS/OLS and DDM in the Warehouse, **sensitivity labels** (Purview Information Protection),
**endorsement** (promoted, certified, master data), domains, lineage view, Purview hub, audit logs.

### 1.8 Lifecycle management (CI/CD)
**Git integration** (Azure DevOps or GitHub) at workspace level: items serialized as folders, branch
out to a feature workspace. **Deployment pipelines**: dev → test → prod stages with deployment rules
(change connections/parameters per stage). **Variable libraries** for per-environment values.
**Database projects** (SQL projects, `.sqlproj`) for Warehouse schema. Automation via the Fabric REST
APIs, the `fab` CLI and the `fabric-cicd` Python library (module 13).

### 1.9 Monitoring
Monitoring hub (runs of pipelines, notebooks, dataflows, Spark jobs), Spark UI and monitoring for
notebooks, **workspace monitoring** (logs in an Eventhouse you can query with KQL), Capacity Metrics
app, Query insights (`queryinsights.*` views) in the Warehouse, alerts with Activator.

## 2. Labs and exercises
| File | Kind |
|---|---|
| `labs/lab01_lakehouse_medallion.md` | Lakehouse, shortcuts, notebook bronze→silver→gold, SQL endpoint, Direct Lake semantic model |
| `labs/lab02_pipelines_and_dataflows.md` | parameterized pipeline with Copy + Notebook + ForEach, Dataflow Gen2, Copy job incremental |
| `labs/lab03_warehouse_security.md` | Warehouse star schema with T-SQL, RLS/CLS/DDM, time travel, clones |
| `labs/lab04_real_time_intelligence.md` | Eventstream with sample data → Eventhouse → KQL → Real-Time Dashboard → Activator |
| `labs/lab05_cicd_and_monitoring.md` | git integration, deployment pipeline with rules, workspace monitoring |
| `exercises/kql_exercises.kql` | 10 KQL exercises (solutions in `solutions/11_microsoft_fabric/`) |
| `exercises/warehouse_exercises.sql` | 8 T-SQL Warehouse exercises (solutions provided) |
| `labs/fabric_notebook_medallion.py` | PySpark notebook source to paste into a Fabric notebook |

## 3. Resources
- Microsoft Learn: **DP-700T00** and the learning paths "Ingest data with Microsoft Fabric",
  "Implement a lakehouse with Microsoft Fabric", "Implement Real-Time Intelligence with Microsoft Fabric",
  "Implement a data warehouse with Microsoft Fabric", "Manage a Microsoft Fabric environment"
- [Fabric decision guide: lakehouse, warehouse, eventhouse](https://learn.microsoft.com/fabric/fundamentals/decision-guide-data-store)
- [OneLake shortcuts](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts) · [Mirroring](https://learn.microsoft.com/fabric/mirroring/overview)
- [Git integration](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration) · [Deployment pipelines](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines)
- [KQL quick reference](https://learn.microsoft.com/kusto/query/kql-quick-reference)
- [Fabric trial](https://learn.microsoft.com/fabric/fundamentals/fabric-trial) · DP-700 [practice assessment](https://learn.microsoft.com/credentials/certifications/fabric-data-engineer-associate/practice/assessment?assessment-type=practice&assessmentId=90)

## 4. Certification mapping
See [docs/certifications/dp-700.md](../../docs/certifications/dp-700.md): this module covers most of
all three DP-700 domains, together with modules 05, 06, 07, 09 and 13.
