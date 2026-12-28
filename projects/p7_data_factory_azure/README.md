# Project 7 · Data Factory on Azure, end to end

**Level:** intermediate to advanced · **After modules:** 17 (and 01, 03) · **Runs on:** your Azure subscription.

Three projects on **one** set of resources: a resource group with one Data Factory, one storage
account (the data lake) and one Azure SQL database on the free offer.

```text
                      ┌──────────────── Data Factory ────────────────┐
 Azure SQL src.* ─────┤ 1. metadata driven incremental load          ├──> lake/raw ──> Azure SQL dw.*
 datos.gov.co  ───────┤ 2. paged open data ingestion                 ├──> lake/raw ──> stg ──> dw.*
 landing/sales/*.csv ─┤ 3. event driven files: validate, load, move  ├──> dw.sales, archive/, rejected/
                      └──────────────────────────────────────────────┘
```

| Guide | You build | Time |
|---|---|---|
| [1 · Incremental warehouse](01_incremental_warehouse.md) | control table, parent and child pipelines, watermarks, upsert | 4 h |
| [2 · Open data ingestion](02_open_data_ingestion.md) | pagination, staging, typed merges, masking personal data | 3 h |
| [3 · Files, events and delivery](03_files_events_and_delivery.md) | trigger, validation, archive, alerts, CI/CD | 3 h |

**Build the pipelines yourself in Data Factory Studio.** Reference versions are in
[`solutions/p7_data_factory_azure`](../../solutions/p7_data_factory_azure/). The Bicep and the
reference pipelines compile, and the open data URLs were checked against the API, but **nothing here
has been run on Azure**: expect to fix details, and reading those errors is part of the job.

## Cost

| Resource | What you pay for |
|---|---|
| Azure SQL | free offer: 100,000 vCore-seconds and 32 GB a month, set to pause instead of billing |
| Data Factory | each activity run, and copy duration × data integration units; no charge while idle |
| Storage | a few cents for this volume |

Before deploying: create a **budget** with an alert (Cost Management → Budgets), for example 5 USD.
The data integration unit hours are the part to watch: these loads are tiny, so keep debug runs few
and delete the resource group when you finish. Check current prices on the
[Data Factory pricing page](https://azure.microsoft.com/pricing/details/data-factory/).

## Deploy

Use **Azure Cloud Shell** (in the portal: it has `az` and `git` and you are already signed in), or
run `az login --use-device-code` in the official CLI container:
`podman run -it --rm -v de-azure:/root/.azure -v "$PWD":/w:z -w /w mcr.microsoft.com/azure-cli`.

```bash
az group create -n rg-de-course -l eastus2
az provider register -n Microsoft.EventGrid            # for the storage trigger of project 3

az deployment group create -g rg-de-course -f projects/p7_data_factory_azure/infra/main.bicep \
  -p prefix=<your initials> \
     sqlAdminLogin="$(az ad signed-in-user show --query userPrincipalName -o tsv)" \
     sqlAdminObjectId="$(az ad signed-in-user show --query id -o tsv)"
```

Note the outputs (`factoryName`, `storageName`, `sqlServer`). Then, in the portal, open the database
`course` → **Query editor**, sign in with Microsoft Entra, accept adding your IP to the firewall,
and run in this order:

1. [`sql/01_control.sql`](sql/01_control.sql): schemas, control table, log, procedures.
2. [`sql/02_source.sql`](sql/02_source.sql): the source system and empty targets.
3. [`sql/05_open_data.sql`](sql/05_open_data.sql): staging and tables for projects 2 and 3.
4. [`sql/03_grant_factory.sql`](sql/03_grant_factory.sql), with your factory's name in it.

The query editor runs a whole script; if it complains about `GO`, run the parts between `GO` lines
one at a time, or use `sqlcmd` in Cloud Shell.

The deployment already created the **linked services** (all with managed identity or anonymous, no
passwords) and **datasets**. Open the factory, *Launch studio*, and look at each of them before you
build: Manage → Linked services → *Test connection*.

## Deploy the reference pipelines (only to compare, or if stuck)

```bash
az deployment group create -g rg-de-course -f solutions/p7_data_factory_azure/pipelines.bicep \
  -p factoryName=<factoryName> storageName=<storageName>
```

This **overwrites** pipelines with the same names. Rename yours first if you want to keep them.

## Tear down

```bash
az group delete -n rg-de-course
```

## What to write down (`NOTES.md`)
Your architecture diagram, run durations and costs from the monitor, one failure you caused and how
you found it, and what you would change for 1000 times the data. That file is what you talk through
in an interview.
