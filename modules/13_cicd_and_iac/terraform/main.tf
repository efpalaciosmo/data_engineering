# Azure landing zone for project 4. Validate and plan only unless you have a budget alert set.
terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
  # TODO: remote state
  # backend "azurerm" { resource_group_name = "...", storage_account_name = "...", container_name = "tfstate", key = "de-course.tfstate" }
}

provider "azurerm" {
  features {}
}

variable "prefix" {
  type    = string
  default = "decourse"
}

variable "location" {
  type    = string
  default = "eastus2"
}

variable "env" {
  type    = string
  default = "dev"
}

locals {
  name = "${var.prefix}-${var.env}"
  tags = { project = "data-engineering-course", env = var.env, owner = "you" }
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-${local.name}"
  location = var.location
  tags     = local.tags
}

# ADLS Gen2: hierarchical namespace is what makes it a data lake
resource "azurerm_storage_account" "lake" {
  name                     = replace("st${local.name}lake", "-", "")
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true
  min_tls_version          = "TLS1_2"
  # TODO: disable shared key access and public network access for a production setup
  tags = local.tags
}

resource "azurerm_storage_container" "uc" {
  name               = "unity-catalog"
  storage_account_id = azurerm_storage_account.lake.id
}

# TODO 1: azurerm_databricks_access_connector "uc" with a SystemAssigned identity
# TODO 2: azurerm_role_assignment giving that identity "Storage Blob Data Contributor" on the storage account
# TODO 3: azurerm_key_vault "kv" (RBAC authorization enabled, soft delete, purge protection)
# TODO 4: azurerm_databricks_workspace "dbw" with sku "premium" (needed for Unity Catalog)
# TODO 5: azurerm_eventhub_namespace + azurerm_eventhub "orders" for project 3 on Azure
# TODO 6: azurerm_consumption_budget_resource_group with an alert at 50% and 90% of a small amount

output "storage_account" { value = azurerm_storage_account.lake.name }
