# Module 13 · CI/CD, testing in pipelines, and infrastructure as code

> **Goal:** ship data pipelines like software: version control, code review, automated tests,
> environment promotion (dev → test → prod) with service principals, and infrastructure defined as
> code. Covers Declarative Automation Bundles (formerly Databricks Asset Bundles), GitHub Actions,
> Fabric git integration + `fabric-cicd`, Terraform and Bicep.

**Time:** ~12 h · **Runs:** locally (validate/plan) + Free Edition or Azure for deploys.

## 1. Theory

### 1.1 What "production-ready" means for a data repo
- Code (not clicks) defines pipelines, jobs, and infra. The UI is for exploring, not for prod changes.
- Every change goes through a pull request with: lint, unit tests, bundle/IaC validation, and a
  deployment to a dev or test environment.
- Environments are isolated (separate workspaces/catalogs, or at least schemas), and prod is deployed
  only by a **service principal** (or managed identity / workload identity federation), never a person.
- Configuration differs per environment through variables, not code edits.
- Secrets live in Key Vault / secret scopes / GitHub environments, never in the repo.

### 1.2 Declarative Automation Bundles (Databricks)
A bundle is a folder with `databricks.yml` describing resources (jobs, pipelines, dashboards, schemas,
volumes, apps, ...) plus your source code, and **targets** (dev/test/prod) with per-target overrides.
```
databricks bundle validate -t dev
databricks bundle deploy -t dev          # uploads code, creates/updates resources
databricks bundle run -t dev orders_job  # runs a job or pipeline
databricks bundle destroy -t dev
```
`mode: development` prefixes resource names with your user and pauses schedules; `mode: production`
enforces stricter checks (e.g., run as a service principal). Bundles are DP-750's "configure and deploy
Declarative Automation Bundles by using the Databricks CLI or REST APIs".

### 1.3 Fabric lifecycle
Option A: **git integration + deployment pipelines** (UI-driven promotion with deployment rules).
Option B: **git as source of truth + `fabric-cicd`** (Python library) in GitHub Actions/Azure Pipelines
to publish items to each workspace, with `parameter.yml` replacing values per environment.
Option C: Fabric REST APIs / `fab` CLI for custom automation. Warehouse schema: SQL database projects.

### 1.4 Infrastructure as code
Terraform (`azurerm` + `databricks` providers) or Bicep for: resource group, ADLS Gen2 storage
(`is_hns_enabled = true`), Key Vault, Databricks workspace (VNet injection, no public IP), Access
Connector (managed identity) for Unity Catalog storage credentials, Event Hubs, budgets.
Fabric capacities can be created with `azurerm_fabric_capacity` / Bicep `Microsoft.Fabric/capacities`;
workspaces and items with the Fabric Terraform provider.
State: remote backend (Azure Storage) with locking; `plan` in PRs, `apply` on merge.

### 1.5 Testing strategy recap
Unit tests (this repo's pytest suite) in CI on every PR; integration tests deploy the bundle to a
test target and run the job on sample data; data tests (expectations) run in every environment.

## 2. What's in this module
| Path | What | Your task |
|---|---|---|
| `bundle/` | a bundle with a job + a pipeline for the module 10 code | fill the `# TODO`s, `databricks bundle validate`, deploy to Free Edition |
| `github_actions/databricks-bundle.yml` | CI: test → validate → deploy dev on PR, prod on main | adapt and copy into `.github/workflows/` of a project repo |
| `fabric_cicd/` | `deploy.py` + `parameter.yml` for `fabric-cicd` | complete the TODOs, dry run against your trial workspace |
| `terraform/` | Azure landing zone for project 4 | complete TODOs, `terraform validate` and `plan` (no apply needed) |
| `bicep/` | same core resources in Bicep | `az bicep build` to validate |

Solutions: [`solutions/13_cicd_and_iac`](../../solutions/13_cicd_and_iac/).

> **Cost warning:** never `apply`/deploy to a paid Azure subscription without a budget alert. Every
> resource here has a free or trial alternative for learning; see docs/setup.md.

## 3. Resources
- [Declarative Automation Bundles](https://learn.microsoft.com/azure/databricks/dev-tools/bundles/) · [bundle configuration reference](https://learn.microsoft.com/azure/databricks/dev-tools/bundles/reference) · [CI/CD with GitHub Actions](https://learn.microsoft.com/azure/databricks/dev-tools/ci-cd/github)
- [Databricks Terraform provider](https://registry.terraform.io/providers/databricks/databricks/latest/docs) · [azurerm provider](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs)
- [fabric-cicd](https://microsoft.github.io/fabric-cicd/) · [Fabric CI/CD options](https://learn.microsoft.com/fabric/cicd/manage-deployment)
- [Workload identity federation for GitHub Actions](https://learn.microsoft.com/azure/databricks/dev-tools/auth/provider-github)

## 4. Certification mapping
DP-750: bundles via CLI/REST, git folders, CI/CD. DP-700: version control, database projects,
deployment pipelines. Databricks Associate §5 (CI/CD 10%), Pro §8 (debugging and deploying).
