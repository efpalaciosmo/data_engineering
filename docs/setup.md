# Setup

Four environments, from free and local to paid cloud. You need the first one from day one; add the
others when the modules ask for them. Every free option, including the Azure emulators, is compared in
[free-labs.md](free-labs.md).

## 1. Local (required, free)

### A. The course container (recommended)
Everything is inside one image: Python 3.12 and the libraries from `uv.lock`, Java 21, Spark, Delta,
Krishiv, DuckDB, JupyterLab, the Databricks CLI, Terraform, Bicep and `psql`. You only need
[podman](https://podman.io/), [uv](https://docs.astral.sh/uv/), git and make on the host.

```bash
git clone https://github.com/efpalaciosmo/data_engineering.git && cd data_engineering
make setup                               # first time: build the image and start the learning container
                                         # course on http://localhost:8000, JupyterLab on http://localhost:8888
make start                               # later days (make stop when you finish)
make box                                 # a shell inside, with the repo mounted at /workspace
make box CMD="make test-solutions"       # or run one command and exit
make up                                  # Postgres (5432) and Redpanda (9092, console 8080), projects 2 and 3
make down                                # stop them
```
- `make` calls `uvx podman-compose`, so there is no compose tool to install. To use another one:
  `make up COMPOSE="docker compose"`.
- Files you edit on the host are the files in the container.
- A port is taken? `SITE_PORT=8001 JUPYTER_PORT=8889 SPARK_UI_PORT=4041 make start`.
- The web site is built when the container starts: after editing a lesson, `make stop start` rebuilds it.
- It does not answer? `make logs`.
- Rebuild after changing `uv.lock` or `docker/`: `make setup` again.
- From the container, the services are `postgres:5432` and `redpanda:9092`, not `localhost`.
- On SELinux hosts (Fedora) the compose file turns labelling off for these containers so that they can
  read the mounted repo.
- Inside a Distrobox, `podman` must reach the host's podman.

### B. Directly on the host
Needs uv (it installs Python 3.12), git, and Java 17 or 21 for Delta and real Spark.
```bash
make local                 # uv sync: creates .venv from uv.lock
make test-fast             # what Krishiv can run, no Java needed: seconds
make test-solutions        # every reference solution on real Spark with Delta (needs Java 17 or 21)
make test-sql              # just the SQL module, against your answers
make test                  # all your exercises: failures are expected until you solve them
make docs                  # re-run the examples in the lessons after you edit one (needs Java for some)
make site serve            # the course web site
```
- **No need to activate anything:** the `make` targets and `uv run <command>` use `.venv` for you. Add a
  library with `uv add <name>`, which also updates `uv.lock`.
- **Two local Spark engines:** [Krishiv](https://pypi.org/project/krishiv/) is a Rust engine that speaks
  the Spark Connect protocol, so normal PySpark code runs on it without Java and starts in under a second.
  It is alpha and batch only (no streaming, RDDs or `DeltaTable`), so Delta and streaming tests are marked
  `jvm` and run on real Spark. Pick the engine with `DE_ENGINE=krishiv` or `DE_ENGINE=spark`. Tests
  default to real Spark (`make test-fast` sets Krishiv). Real work for the certifications happens on
  Databricks Free Edition, not locally.
- **Java:** `java -version` must print 17 or 21. Newer versions (25) fail with Spark 4.0: use the container.
- **Windows:** use WSL2 (Ubuntu) for Spark; it avoids `winutils` problems.
- **Offline/proxy networks:** if Spark cannot download the Delta jars, download `delta-spark_2.13-4.0.x.jar`
  and `delta-storage-4.0.x.jar` from Maven Central into a folder and `export DELTA_JARS_DIR=/that/folder`.

Datasets to practise on are listed in [datasets.md](datasets.md).

## 2. Databricks Free Edition (modules 10, 13, 16; projects 4, 6) – free
1. Sign up at the Databricks Free Edition page (search "Databricks Free Edition"); no credit card.
2. You get a serverless workspace with Unity Catalog (catalog `workspace`), a 2X-Small SQL warehouse,
   Lakeflow pipelines and Jobs, Genie, and sample data (`samples.*`).
3. Limits to know: serverless only (Python and SQL; no RDD API, no R/Scala), small quotas, one active
   pipeline per type, 5 concurrent job tasks, no account console, no Lakeflow Connect database CDC
   connectors, no private networking, non-commercial use only.
   See [Free Edition limitations](https://learn.microsoft.com/azure/databricks/getting-started/free-edition-limitations).
4. The course container already has the CLI (elsewhere, see the
   [install docs](https://learn.microsoft.com/azure/databricks/dev-tools/cli/install)). Then run `databricks auth login --host <your workspace url>`.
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
