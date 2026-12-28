# Project 4 · Production lakehouse on Azure Databricks

**Level:** advanced · **After modules:** 10, 12, 13, 14 · **Runs:** Databricks Free Edition for the data/pipeline parts; Azure for infra (optional, budget alert first).

## Scenario
Turn project 1 + 2 into what a platform team would accept in production: governed, automated,
observable, and cheap to run. Same business domain (taxi trips + an orders OLTP).

## Build
1. **Infrastructure as code** (`infra/`, module 13 Terraform or Bicep): resource group, ADLS Gen2, Access
   Connector, Key Vault, Databricks premium workspace, Event Hubs, budget. `plan` in CI. (Apply only if you choose to, with a budget.)
2. **Unity Catalog design:** catalogs per environment (`dev`, `prod`) with workspace bindings, schemas
   per layer, managed tables, a volume for landing, storage credential + external location for the
   raw container. Groups: `de_engineers`, `de_analysts`, `de_sp_prod` (service principal).
3. **Pipelines:** Auto Loader bronze; Lakeflow Spark Declarative Pipeline for silver/gold with
   expectations and AUTO CDC (SCD2); liquid clustering on silver; materialized views for gold.
4. **Jobs:** Lakeflow Job with pipeline task, SQL quality gate, notification, file-arrival trigger, repair-run drill.
5. **Bundle + CI/CD:** a bundle with `dev` and `prod` targets, GitHub Actions with OIDC, prod run as the service principal.
6. **Governance:** row filter by region, ABAC mask for PII-tagged columns, lineage screenshot, audit query.
7. **Observability and cost:** dashboard over `system.lakeflow.*` and `system.billing.*`; alert on failed
   runs and on daily DBU spend; a written cost estimate per month.
8. **Serving:** a Databricks SQL dashboard and a Genie space over gold.

## Acceptance criteria
- `databricks bundle deploy -t dev` from a clean clone works; prod deploys only from `main` via CI.
- No secrets in the repo; access to raw PII limited to one group; analysts cannot read silver PII.
- A new table in the silver schema with a `pii=email` column is masked without extra work (ABAC).
- A runbook (`RUNBOOK.md`): how to backfill a month, rotate a secret, recover from a bad deployment.
- Architecture diagram + cost estimate in the README.

## Interview angle
This is your "walk me through a system you built" answer. Practice a 3-minute and a 15-minute version.
