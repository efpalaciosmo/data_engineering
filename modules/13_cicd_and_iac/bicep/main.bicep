// Core resources for project 4 in Bicep. Validate with: az bicep build --file main.bicep
param location string = resourceGroup().location
param prefix string = 'decourse'
param env string = 'dev'

var name = '${prefix}${env}'
var tags = { project: 'data-engineering-course', env: env }

resource lake 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'st${name}lake'
  location: location
  tags: tags
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    isHnsEnabled: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
  }
}

// TODO 1: Microsoft.Databricks/accessConnectors with identity type SystemAssigned
// TODO 2: role assignment Storage Blob Data Contributor (ba92f5b4-2d11-453d-a403-e96b0029c9fe) for the connector
// TODO 3: Microsoft.Databricks/workspaces with sku premium and a managedResourceGroupId
// TODO 4: Microsoft.KeyVault/vaults with enableRbacAuthorization true

output storageAccountName string = lake.name
