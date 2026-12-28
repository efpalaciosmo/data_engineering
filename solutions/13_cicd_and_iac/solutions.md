# Module 13 · Solutions

## Bundle
`databricks.yml`, prod target:
```yaml
    run_as:
      service_principal_name: 00000000-0000-0000-0000-000000000000  # the SP application id
```
`resources/orders.pipeline.yml`:
```yaml
      continuous: false
      channel: CURRENT
```
`resources/orders.job.yml`:
```yaml
variables:            # in databricks.yml
  warehouse_id:
    lookup:
      warehouse: "Serverless Starter Warehouse"

      tasks:
        - task_key: ingest
          max_retries: 2
          min_retry_interval_millis: 60000
          pipeline_task:
            pipeline_id: ${resources.pipelines.orders_pipeline.id}
        - task_key: quality_gate
          depends_on:
            - task_key: ingest
          sql_task:
            warehouse_id: ${var.warehouse_id}
            file:
              path: ../src/quality_gate.sql
```
(The SQL file queries `orders_silver` unqualified; set the catalog/schema in the query or qualify it
with `${var.catalog}.silver.orders_silver` via a parameter.)

## GitHub Actions
Add to `deploy-dev` after deploy:
```yaml
      - run: databricks bundle run -t dev orders_job
```
`bundle run` waits for the run and returns non-zero on failure, which fails the PR check.

## fabric-cicd
Add `- find_value: "<dev workspace guid>"` with per-environment `replace_value`s. Keep
`unpublish_all_orphan_items` in TEST; in PROD prefer an explicit, reviewed deletion.

## Terraform (TODOs 1–6)
```hcl
resource "azurerm_databricks_access_connector" "uc" {
  name                = "ac-${local.name}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  identity { type = "SystemAssigned" }
}

resource "azurerm_role_assignment" "uc_storage" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.uc.identity[0].principal_id
}

data "azurerm_client_config" "current" {}

resource "azurerm_key_vault" "kv" {
  name                       = "kv-${local.name}"
  location                   = azurerm_resource_group.rg.location
  resource_group_name        = azurerm_resource_group.rg.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true   # older provider versions: enable_rbac_authorization
  purge_protection_enabled   = true
  soft_delete_retention_days = 7
}

resource "azurerm_databricks_workspace" "dbw" {
  name                        = "dbw-${local.name}"
  resource_group_name         = azurerm_resource_group.rg.name
  location                    = azurerm_resource_group.rg.location
  sku                         = "premium"
  managed_resource_group_name = "rg-${local.name}-dbw-managed"
  tags                        = local.tags
}

resource "azurerm_eventhub_namespace" "ehns" {
  name                = "ehns-${local.name}"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku                 = "Standard"   # Kafka endpoint needs Standard or above
  capacity            = 1
}

resource "azurerm_eventhub" "orders" {
  name              = "orders"
  namespace_id      = azurerm_eventhub_namespace.ehns.id
  partition_count   = 2
  message_retention = 1
}

resource "azurerm_consumption_budget_resource_group" "budget" {
  name              = "budget-${local.name}"
  resource_group_id = azurerm_resource_group.rg.id
  amount            = 20
  time_grain        = "Monthly"
  time_period { start_date = "2027-01-01T00:00:00Z" }
  notification {
    enabled        = true
    threshold      = 50
    operator       = "GreaterThan"
    contact_emails = ["you@example.com"]
  }
  notification {
    enabled        = true
    threshold      = 90
    operator       = "GreaterThan"
    contact_emails = ["you@example.com"]
  }
}
```
Provider argument names change between major versions: always run `terraform validate` and check
the registry docs for your pinned version.

## Bicep (TODOs 1–4)
```bicep
resource connector 'Microsoft.Databricks/accessConnectors@2024-05-01' = {
  name: 'ac-${name}'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {}
}

resource blobContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(lake.id, connector.id, 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  scope: lake
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalId: connector.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource dbw 'Microsoft.Databricks/workspaces@2024-05-01' = {
  name: 'dbw-${name}'
  location: location
  sku: { name: 'premium' }
  properties: {
    managedResourceGroupId: subscriptionResourceId('Microsoft.Resources/resourceGroups', 'rg-${name}-dbw-managed')
  }
}

resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-${name}'
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enablePurgeProtection: true
  }
}
```
