# Module 10 · The Databricks platform (Azure Databricks + Free Edition)

> **Goal:** move what you built locally onto Databricks the way production teams use it: Unity
> Catalog, serverless compute, volumes, Auto Loader, Lakeflow Spark Declarative Pipelines with
> expectations, Lakeflow Jobs, Databricks SQL and Genie. Everything here runs on the free
> **Databricks Free Edition**; notes say where Azure Databricks differs.

**Time:** ~16 h · **Runs on:** Databricks Free Edition (setup in [docs/setup.md](../../docs/setup.md)).

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [Architecture and compute](lessons/01_workspace_and_compute.md) | 2 h | pick compute and control cost |
| 2 | [Unity Catalog](lessons/02_unity_catalog.md) | 2.5 h | permissions, managed and external, masks, lineage |
| 3 | [Ingestion and pipelines](lessons/03_ingestion_and_pipelines.md) | 3 h | Auto Loader, COPY INTO, declarative pipelines, AUTO CDC |
| 4 | [Jobs, bundles and operations](lessons/04_jobs_bundles_and_operations.md) | 2.5 h | orchestrate, deploy, debug |

Code in these lessons runs on Databricks, not locally. Run it in the labs.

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
