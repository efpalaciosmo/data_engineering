# Module 10 · The Databricks platform (Azure Databricks + Free Edition)

> **Goal:** move what you built locally onto Databricks the way production teams use it: Unity
> Catalog, serverless compute, volumes, Auto Loader, Lakeflow Spark Declarative Pipelines with
> expectations, Lakeflow Jobs, Databricks SQL and Genie. Everything here runs on the free
> **Databricks Free Edition**; notes say where Azure Databricks differs.

**Time:** ~16 h · **Runs on:** Databricks Free Edition (setup in [docs/setup.md](../../docs/setup.md)).

## 1. Theory

### 1.1 Architecture
- **Control plane** (Databricks-managed: UI, jobs scheduler, notebooks, Unity Catalog service) and
  **compute plane** (where data is processed: *serverless* in Databricks' account, or *classic* VMs
  in your Azure subscription/VNet).
- **Account** → **metastore** (one per region) → **workspaces** attached to it.
- **Unity Catalog namespace:** `catalog.schema.table|view|volume|function|model`. Securable objects
  also include external locations, storage credentials, connections, and shares.
- **Volumes** hold non-tabular files (`/Volumes/catalog/schema/volume/path`). Use them as landing
  zones instead of DBFS (legacy).

### 1.2 Compute choices (DP-750 asks this a lot)
| Compute | Use for | Notes |
|---|---|---|
| Serverless notebooks/jobs | most new work | fast start, no tuning, Spark Connect (no RDD/`sparkContext`) |
| Classic job compute | scheduled jobs that need custom libs, init scripts, specific VMs | cheaper DBU rate than all-purpose, ends with the job |
| All-purpose (classic) | interactive dev shared by a team | most expensive; set auto-termination |
| SQL warehouse (serverless/pro/classic) | BI, Databricks SQL, Genie, dbt | Photon, query history, intelligent workload management |
| Lakeflow pipeline compute | declarative pipelines | serverless or classic, enhanced autoscaling |

Access modes: **standard** (formerly shared; multi-user, fine-grained UC enforcement) and
**dedicated** (formerly single user; one user or group, needed for some ML/RDD workloads). Cluster
**policies** limit what users can create (cost and security).

### 1.3 Lakeflow, the data engineering suite
- **Lakeflow Connect:** managed ingestion connectors (Salesforce, SQL Server, SharePoint, ...) and
  standard connectors (files, Kafka).
- **Lakeflow Spark Declarative Pipelines** (formerly Delta Live Tables): you declare *streaming
  tables* and *materialized views*; the engine works out dependencies, incremental refresh, retries,
  expectations, and CDC (`AUTO CDC`). Python: `from pyspark import pipelines as dp`.
- **Lakeflow Jobs:** orchestration (module 08).

Streaming table vs materialized view: a **streaming table** processes each input row once
(append-only sources, ingestion with Auto Loader, CDC targets); a **materialized view** is
recomputed (incrementally when possible) to reflect its query (aggregations, joins, gold).

### 1.4 Databricks SQL and AI/BI
SQL warehouses, the SQL editor, dashboards, alerts, and **Genie** (natural-language questions over
curated tables, tuned with instructions, example SQL and trusted assets). DP-750 includes configuring
Genie instructions. Module 16 goes further into AI functions.

### 1.5 Azure-specific pieces (not in Free Edition)
Workspace deployment (VNet injection, private link, no public IP), Microsoft Entra ID SCIM provisioning,
Azure Key Vault-backed secret scopes, managed identities via the Access Connector for Azure Databricks
(storage credential for UC), ADLS Gen2 external locations, Azure Monitor diagnostic logs, ADF calling
Databricks jobs. See module 14 and project 4.

## 2. Labs (import the `labs/*.py` files into your workspace: Workspace → Import → File)
| Lab | What you do |
|---|---|
| `lab01_unity_catalog.py` | create schemas and a volume, managed tables, views, grants, `DESCRIBE`, lineage tab |
| `lab02_autoloader_landing.py` | generate JSON files into a volume, ingest with Auto Loader (`availableNow`), inspect `_rescued_data` |
| `lab03_lakeflow_pipeline.py` | a bronze→silver→gold declarative pipeline with expectations and AUTO CDC (SCD2) |
| `lab04_jobs_and_sql.md` | schedule the pipeline + a SQL task in a Lakeflow Job, task values, alert, a dashboard and a Genie space |
| `lab05_system_tables.sql` | query billing, job runs, lineage and audit system tables |

Exercise inside each lab: cells marked `# TODO` with a short task. Solutions in
[`solutions/10_databricks_platform`](../../solutions/10_databricks_platform/).

## 3. Resources
- [Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition) · [limitations](https://learn.microsoft.com/azure/databricks/getting-started/free-edition-limitations)
- [Unity Catalog](https://learn.microsoft.com/azure/databricks/data-governance/unity-catalog/) · [Volumes](https://learn.microsoft.com/azure/databricks/volumes/)
- [Lakeflow Spark Declarative Pipelines](https://learn.microsoft.com/azure/databricks/ldp/) · [Python reference](https://learn.microsoft.com/azure/databricks/ldp/developer/python-ref) · [AUTO CDC](https://learn.microsoft.com/azure/databricks/ldp/cdc)
- [Compute configuration recommendations](https://learn.microsoft.com/azure/databricks/compute/cluster-config-best-practices) · [Serverless limitations](https://learn.microsoft.com/azure/databricks/compute/serverless/limitations)
- Microsoft Learn: **DP-750T00** course and the "Implement data engineering solutions using Azure Databricks" learning paths
- Databricks Academy (free): *Data Engineering with Databricks*, *Get Started with Databricks for Data Engineering*

## 4. Certification mapping
DP-750 "Set up and configure an Azure Databricks environment" (15–20%) and "Prepare and process data"
(30–35%). Databricks Associate §1–4.
