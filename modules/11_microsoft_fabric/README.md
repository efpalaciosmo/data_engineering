# Module 11 · Microsoft Fabric for data engineers (DP-700 core)

> **Goal:** be productive in Fabric at work and pass DP-700: OneLake, Lakehouse vs Warehouse vs
> Eventhouse, shortcuts and mirroring, Data Factory pipelines and Dataflow Gen2, Spark notebooks,
> Real-Time Intelligence with Eventstream and KQL, security, CI/CD and monitoring.

**Time:** ~25 h · **Runs on:** a Fabric trial capacity (60 days, see [docs/setup.md](../../docs/setup.md)) or your work tenant (use a sandbox workspace).

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [OneLake, workspaces and data stores](lessons/01_onelake_and_data_stores.md) | 2.5 h | pick a store; shortcuts and mirroring |
| 2 | [Ingest and transform](lessons/02_ingest_and_transform.md) | 3 h | Copy job, pipelines, Dataflow Gen2, notebooks, V-Order |
| 3 | [Warehouse and T-SQL](lessons/03_warehouse_and_tsql.md) | 2.5 h | load, upsert, concurrency, time travel, slow queries |
| 4 | [Real-Time Intelligence and KQL](lessons/04_real_time_intelligence.md) | 3 h | Eventstream, windows, KQL, materialized views |
| 5 | [Security and governance](lessons/05_security_and_governance.md) | 2 h | roles, RLS, CLS, masking, OneLake security |
| 6 | [Deploying, monitoring and optimising](lessons/06_cicd_monitoring_optimization.md) | 2.5 h | Git, deployment pipelines, errors, throttling |

Fabric cannot run on your machine: the lessons teach, the labs below are where you run it.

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
