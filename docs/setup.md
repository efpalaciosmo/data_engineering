# Setup

Four environments, from free and local to paid cloud. You need the first one from day one; add the
others when the modules ask for them. Every free option, including the Azure emulators, is compared in
[free-labs.md](free-labs.md).

## 1. Local (required, free)
Needs Python 3.11–3.13, Java 17 or 21 (for Spark), git, and optionally Docker.
```bash
git clone https://github.com/efpalaciosmo/data_engineering.git && cd data_engineering
make setup                 # creates .venv and installs pyspark, delta-spark, duckdb, krishiv, pytest, ruff...
source .venv/bin/activate
make test-fast             # reference solutions on Krishiv, no Java needed: seconds
make test-solutions        # same on real Spark with Delta: proves your Java setup works
make test-sql              # just the SQL module, against your answers
make test                  # all your exercises: failures are expected until you solve them
make docs                  # re-run the examples in the lessons after you edit one
```
- **Two local Spark engines:** [Krishiv](https://pypi.org/project/krishiv/) is a Rust engine that speaks
  the Spark Connect protocol, so normal PySpark code runs on it without Java and starts in under a second.
  The lessons and most tests use it. It is alpha and batch only (no streaming, RDDs or `DeltaTable`),
  so Delta and streaming tests are marked `jvm` and run on real Spark. Pick the engine with
  `DE_ENGINE=krishiv` or `DE_ENGINE=spark`. Tests default to real Spark (`make test-fast` sets Krishiv); the lesson examples use Krishiv when it is installed.
  Real work for the certifications happens on Databricks Free Edition, not locally.
- **Windows:** use WSL2 (Ubuntu) for Spark; it avoids `winutils` problems.
- **Java:** `java -version` must print 17 or 21. On macOS `brew install openjdk@21`; on Ubuntu `sudo apt install openjdk-21-jdk`.
- **Docker alternative:** `make up` builds a JupyterLab image with Java + Spark (port 8888) and starts
  Postgres (port 5432, project 2) and Redpanda (Kafka API on 9092, console on 8080, project 3).
- **Offline/proxy networks:** if Spark cannot download the Delta jars, download `delta-spark_2.13-4.0.x.jar`
  and `delta-storage-4.0.x.jar` from Maven Central into a folder and `export DELTA_JARS_DIR=/that/folder`.

## 2. Databricks Free Edition (modules 10, 13, 16; projects 4, 6) – free
1. Sign up at the Databricks Free Edition page (search "Databricks Free Edition"); no credit card.
2. You get a serverless workspace with Unity Catalog (catalog `workspace`), a 2X-Small SQL warehouse,
   Lakeflow pipelines and Jobs, Genie, and sample data (`samples.*`).
3. Limits to know: serverless only (Python and SQL; no RDD API, no R/Scala), small quotas, one active
   pipeline per type, 5 concurrent job tasks, no account console, no Lakeflow Connect database CDC
   connectors, no private networking, non-commercial use only.
   See [Free Edition limitations](https://learn.microsoft.com/azure/databricks/getting-started/free-edition-limitations).
4. Install the CLI locally for bundles: see the [Databricks CLI install docs](https://learn.microsoft.com/azure/databricks/dev-tools/cli/install),
   then `databricks auth login --host <your workspace url>`.
5. For Azure-only topics (VNet injection, Access Connector, Key Vault scopes, Entra SCIM), read the docs
   and do the Microsoft Learn sandboxes in the DP-750 learning paths, which give temporary Azure resources for free.

## 3. Microsoft Fabric (module 11; project 5)
- **At work:** ask for a sandbox/dev workspace on a non-production capacity. Do not use company data in
  this public repo.
- **Personal trial:** at app.fabric.microsoft.com → Account manager → *Start trial*. 60 days of a
  trial capacity (F4 or F64 depending on availability), 1 TB OneLake. Copilot, AI functions, data agents
  and Private Link are not included in the trial. Start it when you begin module 11 so the 60 days
  cover modules 11 + project 5. See [Fabric trial](https://learn.microsoft.com/fabric/fundamentals/fabric-trial).
- A trial needs a work or school account; personal Microsoft accounts are not accepted. The
  [Microsoft 365 Developer Program](https://developer.microsoft.com/microsoft-365/dev-program) may give you a test tenant if you qualify.

## 4. Azure subscription (optional; projects 3 on Azure, 4 infra)
**Before creating anything that costs money:**
1. Create a **budget** with alerts (Cost Management → Budgets) at 50% and 90% of a small amount.
2. Use one resource group per project and delete it when done (`az group delete -n <rg>`).
3. Prefer `terraform plan` / `az deployment what-if` to understand cost before `apply`.
4. Stop compute: Databricks auto-termination 10–20 minutes, pause Fabric F-SKU capacities, delete Event Hubs namespaces.
Free options: Azure free account credits (new accounts), Microsoft Learn sandboxes, Visual Studio subscription credits if your employer provides one.

## Editor
VS Code with the Python, Ruff, Jupyter and Databricks extensions works well. The Databricks extension
lets you run local files on your workspace's serverless compute (Databricks Connect).
