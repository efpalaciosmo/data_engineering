# Free labs: what you can practice without paying

You asked whether there are emulators for Azure and Databricks so you can do labs for free, and
whether trials are worth it. Yes to both, with limits. This page says what each free option covers,
what it can't do, and which modules use it. Checked against Microsoft Learn and the Databricks docs
in December 2026; free offers change, so check the linked page before you sign up.

**The short version**

1. **Local (free forever):** Python, SQL (DuckDB), PySpark (Krishiv or local Spark), Delta, and containers
   emulators for Blob storage, Event Hubs, Cosmos DB and Azure SQL. Covers modules 01 to 09 and most tests.
2. **Databricks Free Edition (free, no card):** the real Databricks platform, serverless. Covers the
   Databricks exams' hands-on part. Use it from week 2.
3. **Fabric trial (60 days, free):** the real Fabric. Start it when you begin the Fabric weeks, so the
   60 days cover them (end of week 3 of the 8-week plan).
4. **Azure free account (credit for 30 days, then free services):** only for what nothing else
   covers: Azure Databricks networking, Key Vault, Entra identities, Data Factory, real ADLS Gen2.
   Keep it for the last weeks and set a budget alert first.

There is **no local emulator for Databricks, Fabric, Data Factory or ADLS Gen2**. For those, use Free
Edition, the Fabric trial, or a small Azure subscription.

## 1. What each option covers

| Option | Cost and account | What it gives you | What it can't do | Modules |
|---|---|---|---|---|
| **DuckDB** (in the repo) | free | SQL engine for module 01; runs the SQL lessons and tests | not T-SQL or Spark SQL: the dialect notes in SQL lesson 9 cover the differences | 01, 03 |
| **Krishiv** (`DE_ENGINE=krishiv`) | free, `uv sync --extra krishiv` | PySpark DataFrames and SQL with no JVM, starts in under a second; runs the PySpark lessons and most tests | batch only: no streaming, RDDs, `DeltaTable` API or `DESCRIBE HISTORY`; alpha software; needs a CPU from about 2015 or later (x86-64-v3) | 04, 06, 09, tests |
| **Local Spark + Delta** (JVM) | free, Java 17/21 | full open-source Spark 4.0 and Delta 4.0: streaming, MERGE, time travel, CDF, Spark UI | no Unity Catalog permissions, no Photon, no serverless, no Databricks-only features (Auto Loader, Lakeflow pipelines, liquid clustering on managed tables) | 04 to 07, 12 |
| **Azurite** (container) | free | Azure Blob, Queue and Table storage API on localhost | **no ADLS Gen2** (no hierarchical namespace, no `abfss://`), no Azure Files, no Entra ID auth | 06 (landing zone), 08 |
| **Event Hubs emulator** (container) | free; you accept its license (`ACCEPT_EULA`) yourself | Event Hubs over AMQP **and Kafka** (producer and consumer APIs); 1 namespace, up to 10 event hubs | no Capture, no schema registry, no Entra ID, no autoscale; data is lost when the container restarts; needs Azurite running | 07, project 3 |
| **Service Bus emulator** (container) | free; you accept its license | queues and topics over AMQP | AMQP only; uses a SQL Server container you also license | 08 (optional) |
| **Cosmos DB emulator vNext** (container) | free | API for NoSQL in gateway mode, Data Explorer on port 1234, change feed | NoSQL API only, a subset of features, **no authentication enforced** (never expose it) | 06 (CDC source, optional) |
| **Azure SQL Database container** (container, preview) | free, no subscription or card | the Azure SQL Database engine (not SQL Server) for T-SQL, ORMs and CI | no backups, high availability, elastic pools or serverless pause; preview limits | 01 (T-SQL practice), 06, project 2 |
| **SQL Server container** (container) | free Developer edition | SQL Server T-SQL, CDC on tables | it's SQL Server, not Azure SQL or Fabric Warehouse | 06, project 2 |
| **Kusto (ADX) emulator** (container) | free | KQL queries locally, close to Fabric Real-Time Intelligence and Eventhouse | no streaming ingestion, no auth | 11 (KQL practice) |
| **Databricks Free Edition** | free, no card, non-commercial | serverless workspace with Unity Catalog (catalog `workspace`), notebooks, SQL warehouse, Lakeflow pipelines and Jobs, Genie, sample data | serverless only (no classic clusters, no RDDs, no R/Scala), small quotas, no account console, no private networking, no CDC connectors | 05, 06, 09, 10, 12 to 14, projects 4 and 6 |
| **Fabric trial** | free for 60 days; needs a work or school account | Lakehouse, Warehouse, notebooks, Data Factory pipelines and Dataflows Gen2, Eventstream, Eventhouse | no Copilot or AI functions, no private links; capacity size varies | 11, 13, 14, project 5, DP-700 |
| **Azure free account** | credit for the first 30 days, then 12 months of some free services and always-free services; needs a card | real Azure: ADLS Gen2, Azure Databricks workspaces, Key Vault, Data Factory, Entra ID | the credit runs out fast with Databricks clusters; set a budget alert before creating anything | 13, 14, project 4 |
| **Azure for Students** | credit with no card, if you have a school email | same as above | you must be eligible as a student | same |
| **Azure SQL Database free offer** | free monthly allowance in a subscription | a real serverless Azure SQL database | its own eligibility and limits | 06, project 2 |
| **Microsoft Learn sandboxes** | free, sign in with a Microsoft account | some Learn modules open a temporary Azure subscription for that exercise | only the resources the module needs, for a few hours | DP-750, DP-700 learning paths |

Why Databricks Free Edition beats a local "Databricks emulator": nothing reproduces Unity Catalog,
Auto Loader, Lakeflow and serverless locally, and those are exactly what the Databricks exams and DP-750
ask about. Free Edition is the real thing, for free.

## 2. Local emulators: start them

The commands use **podman**; they also work with `docker` in its place. Start only what a module needs.
Each emulator's license is yours to read and accept; the commands below don't accept it for you.

**Azurite (Blob, Queue, Table):**
```bash
podman run -d --name azurite -p 127.0.0.1:10000-10002:10000-10002 \
  mcr.microsoft.com/azure-storage/azurite
# connection string for SDKs: "UseDevelopmentStorage=true"
```
From Python: `uv run --with azure-storage-blob python`, then
`BlobServiceClient.from_connection_string("UseDevelopmentStorage=true")`. Use it to practice the
landing-zone pattern of module 06 (upload files, list new ones, move processed ones). Spark's
`abfss://` driver needs ADLS Gen2, which Azurite doesn't emulate, so for Spark read the files from a
local folder and keep the storage code separate (that also makes it testable).

**Event Hubs emulator (with Kafka):** follow
[Test locally with the Event Hubs emulator](https://learn.microsoft.com/azure/event-hubs/test-locally-with-event-hub-emulator).
It runs from the official installer repository with a `config.json` that lists your event hubs and
an `.env` file where you set `ACCEPT_EULA` after reading the license. Connection string:
`Endpoint=sb://localhost;SharedAccessKeyName=RootManageSharedAccessKey;SharedAccessKey=SAS_KEY_VALUE;UseDevelopmentEmulator=true;`
Kafka clients use SASL_PLAINTEXT with user `$ConnectionString` and that string as the password.
Module 07 and project 3 already run on **Redpanda** (`make up`), which speaks the same Kafka protocol;
switch to the emulator when you want the Event Hubs SDK or connection strings.

**Cosmos DB emulator vNext:**
```bash
podman run -d --name cosmos -p 127.0.0.1:8081:8081 -p 127.0.0.1:8082:8080 -p 127.0.0.1:1234:1234 \
  mcr.microsoft.com/cosmosdb/linux/azure-cosmos-emulator:vnext-latest
# endpoint http://localhost:8081, Data Explorer http://localhost:1234, readiness http://localhost:8082/ready
```

**Azure SQL Database container (preview):** easiest from VS Code with the MSSQL extension
(New Deployment → Azure SQL Database container), which checks Docker, asks you to accept its terms
and saves the connection. See
[Build with Azure SQL Database container](https://learn.microsoft.com/azure/azure-sql/database/azure-sql-database-container-quickstart).
Use it to run the module 01 exercises in T-SQL and see the dialect differences for yourself.

## 3. Cloud trials: when to start each one

| Week (8-week plan) | Start | Why then |
|---|---|---|
| 1 | Databricks Free Edition account | free, no time limit; you use it from week 2 |
| 3 (end) | Fabric trial (60 days) | covers the Fabric weeks and DP-700 with room to spare |
| 5 | Azure free account | for Data Factory on real Azure (project 7) and the DP-750 review; set the budget first |

Before you create anything in a paid subscription: a budget with alerts (Cost Management → Budgets),
one resource group per project, auto-termination of 10 to 20 minutes on any Databricks cluster, and
`az group delete` when you finish. [setup.md](setup.md) has the details.

## 4. What still needs a real subscription

- Azure Databricks workspace networking (VNet injection, private endpoints), the Access Connector for
  Unity Catalog, Key Vault-backed secret scopes, Entra SCIM: read the docs and do the Learn sandboxes;
  build them for real only in project 4, with a budget alert.
- Azure Data Factory: the Fabric trial's Data Factory covers the same pipeline concepts for DP-700.
- ADLS Gen2 with `abfss://`: Databricks Free Edition gives you Unity Catalog volumes and managed
  tables instead, which is how most new projects work anyway.
