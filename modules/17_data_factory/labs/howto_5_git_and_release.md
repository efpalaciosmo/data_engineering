# How to · Git, environments and releases

## Set up
1. One factory per environment: `dev`, `test`, `prod`, each in its own resource group.
2. Only **dev** is connected to Git (Studio → *Set up code repository*).
3. Work on a feature branch, open a pull request into the collaboration branch (`main`).

## Release
- **Publish** from `main` writes an ARM template to the `adf_publish` branch; or build the template
  in the pipeline with the `@microsoft/azure-data-factory-utilities` npm package (no manual publish).
- Deploy that template to test and prod with per-environment **parameters** (linked service URLs,
  factory name). Secrets come from Key Vault, never from parameter files.
- Stop triggers before, start them after.
- What differs between environments must be a parameter or a global parameter, not edited by hand.

## Rules that save you
- Nobody edits prod in the portal; a fix goes through dev.
- Use the same linked service **names** everywhere; only their targets change.
- Keep integration runtime names identical across environments.

## Fabric instead
Git integration per workspace, deployment pipelines between stages, variable libraries for per-stage
values: [module 11 lesson 6](../../11_microsoft_fabric/lessons/06_cicd_monitoring_optimization.md).
