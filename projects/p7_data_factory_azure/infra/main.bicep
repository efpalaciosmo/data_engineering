// One resource group for every Data Factory project: storage (data lake), Azure SQL (free offer),
// the factory, its permissions, linked services and datasets. Pipelines are yours to build.
targetScope = 'resourceGroup'

@description('3 to 10 lowercase letters or digits, used to build unique resource names')
@minLength(3)
@maxLength(10)
param prefix string

param location string = resourceGroup().location

@description('Sign-in name of the Microsoft Entra user that administers the SQL server')
param sqlAdminLogin string

@description('Object id of that user: az ad signed-in-user show --query id -o tsv')
param sqlAdminObjectId string

var suffix = uniqueString(resourceGroup().id)
var storageName = take('${prefix}${suffix}', 24)
var sqlServerName = '${prefix}-sql-${suffix}'
var factoryName = '${prefix}-adf-${suffix}'
var databaseName = 'course'
var blobContributor = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe' // Storage Blob Data Contributor

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    isHnsEnabled: true // Data Lake Storage Gen2
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = [
  for name in ['landing', 'lake']: {
    parent: blobService
    name: name
  }
]

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: sqlServerName
  location: location
  properties: {
    minimalTlsVersion: '1.2'
    administrators: {
      administratorType: 'ActiveDirectory'
      azureADOnlyAuthentication: true // no SQL passwords anywhere
      principalType: 'User'
      login: sqlAdminLogin
      sid: sqlAdminObjectId
      tenantId: tenant().tenantId
    }
  }
}

// Lets the Azure integration runtime reach the server. Add your own IP in the portal to use the query editor.
resource allowAzure 'Microsoft.Sql/servers/firewallRules@2023-08-01-preview' = {
  parent: sqlServer
  name: 'AllowAllWindowsAzureIps'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource database 'Microsoft.Sql/servers/databases@2023-08-01-preview' = {
  parent: sqlServer
  name: databaseName
  location: location
  sku: { name: 'GP_S_Gen5', tier: 'GeneralPurpose', family: 'Gen5', capacity: 2 }
  properties: {
    useFreeLimit: true
    freeLimitExhaustionBehavior: 'AutoPause' // never bill past the free monthly amount
    autoPauseDelay: 60
    minCapacity: json('0.5')
  }
}

resource factory 'Microsoft.DataFactory/factories@2018-06-01' = {
  name: factoryName
  location: location
  identity: { type: 'SystemAssigned' }
}

resource factoryWritesLake 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, factory.id, blobContributor)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', blobContributor)
    principalId: factory.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

// ---------------------------------------------------------------- linked services (managed identity)

resource lsSql 'Microsoft.DataFactory/factories/linkedservices@2018-06-01' = {
  parent: factory
  name: 'ls_sql'
  properties: {
    type: 'AzureSqlDatabase'
    typeProperties: {
      server: sqlServer.properties.fullyQualifiedDomainName
      database: database.name
      encrypt: 'mandatory'
      trustServerCertificate: false
      authenticationType: 'SystemAssignedManagedIdentity'
    }
  }
}

resource lsLake 'Microsoft.DataFactory/factories/linkedservices@2018-06-01' = {
  parent: factory
  name: 'ls_lake'
  properties: {
    type: 'AzureBlobFS'
    typeProperties: { url: storage.properties.primaryEndpoints.dfs }
  }
}

resource lsDatos 'Microsoft.DataFactory/factories/linkedservices@2018-06-01' = {
  parent: factory
  name: 'ls_datos_gov'
  properties: {
    type: 'HttpServer'
    typeProperties: {
      url: 'https://www.datos.gov.co/resource/'
      authenticationType: 'Anonymous'
      enableServerCertificateValidation: true
    }
  }
}

// ---------------------------------------------------------------- datasets (all parameterised)

var lake = { referenceName: lsLake.name, type: 'LinkedServiceReference' }
var str = { type: 'String' }
var csv = {
  columnDelimiter: ','
  quoteChar: '"'
  escapeChar: '"'
  firstRowAsHeader: true
}

resource dsSqlTable 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_sql_table'
  properties: {
    type: 'AzureSqlTable'
    linkedServiceName: { referenceName: lsSql.name, type: 'LinkedServiceReference' }
    parameters: { schema: str, table: str }
    typeProperties: {
      schema: { value: '@dataset().schema', type: 'Expression' }
      table: { value: '@dataset().table', type: 'Expression' }
    }
  }
}

// For queries (Lookup and Copy with sqlReaderQuery): no table needed.
resource dsSqlQuery 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_sql_query'
  properties: {
    type: 'AzureSqlTable'
    linkedServiceName: { referenceName: lsSql.name, type: 'LinkedServiceReference' }
    typeProperties: {}
  }
}

resource dsParquet 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_lake_parquet'
  properties: {
    type: 'Parquet'
    linkedServiceName: lake
    parameters: { folder: str, file: str }
    typeProperties: {
      location: {
        type: 'AzureBlobFSLocation'
        fileSystem: 'lake'
        folderPath: { value: '@dataset().folder', type: 'Expression' }
        fileName: { value: '@dataset().file', type: 'Expression' }
      }
      compressionCodec: 'snappy'
    }
  }
}

resource dsLandingCsv 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_landing_csv'
  properties: {
    type: 'DelimitedText'
    linkedServiceName: lake
    parameters: { folder: str, file: str }
    typeProperties: union(csv, {
      location: {
        type: 'AzureBlobFSLocation'
        fileSystem: 'landing'
        folderPath: { value: '@dataset().folder', type: 'Expression' }
        fileName: { value: '@dataset().file', type: 'Expression' }
      }
    })
  }
}

// Byte for byte copies and deletes (archive and reject).
resource dsBinary 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_landing_binary'
  properties: {
    type: 'Binary'
    linkedServiceName: lake
    parameters: { folder: str, file: str }
    typeProperties: {
      location: {
        type: 'AzureBlobFSLocation'
        fileSystem: 'landing'
        folderPath: { value: '@dataset().folder', type: 'Expression' }
        fileName: { value: '@dataset().file', type: 'Expression' }
      }
    }
  }
}

resource dsDatosCsv 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'ds_datos_csv'
  properties: {
    type: 'DelimitedText'
    linkedServiceName: { referenceName: lsDatos.name, type: 'LinkedServiceReference' }
    parameters: { relativeUrl: str }
    typeProperties: union(csv, {
      location: {
        type: 'HttpServerLocation'
        relativeUrl: { value: '@dataset().relativeUrl', type: 'Expression' }
      }
    })
  }
}

output factoryName string = factory.name
output storageName string = storage.name
output sqlServer string = sqlServer.properties.fullyQualifiedDomainName
output database string = database.name
