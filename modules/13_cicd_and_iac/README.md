# Module 13 · CI/CD, testing in pipelines, and infrastructure as code

> **Goal:** ship data pipelines like software: version control, code review, automated tests,
> environment promotion (dev → test → prod) with service principals, and infrastructure defined as
> code. Covers Declarative Automation Bundles (formerly Databricks Asset Bundles), GitHub Actions,
> Fabric git integration + `fabric-cicd`, Terraform and Bicep.

**Time:** ~12 h · **Runs:** locally (validate/plan) + Free Edition or Azure for deploys.

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · Git, tests and CI](lessons/01_git_tests_and_ci.md) | pull requests, checks, federated identity, gates | 3 h |
| [2 · Declarative Automation Bundles](lessons/02_declarative_automation_bundles.md) | resources, targets, modes, deploy | 3 h |
| [3 · IaC and Fabric releases](lessons/03_iac_and_fabric.md) | Terraform, Bicep, state, deployment pipelines, `fabric-cicd` | 3 h |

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
