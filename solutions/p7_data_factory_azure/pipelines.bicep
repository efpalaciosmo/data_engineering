// Reference pipelines and the storage event trigger. Deploy after infra/main.bicep, into the same resource group:
//   az deployment group create -g <rg> -f solutions/p7_data_factory_azure/pipelines.bicep \
//     -p factoryName=<factory> storageName=<storage>
param factoryName string
param storageName string

resource factory 'Microsoft.DataFactory/factories@2018-06-01' existing = { name: factoryName }
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' existing = { name: storageName }

resource table 'Microsoft.DataFactory/factories/pipelines@2018-06-01' = {
  parent: factory
  name: 'pl_incremental_table'
  properties: loadJsonContent('pipelines/pl_incremental_table.json').properties
}

resource parent 'Microsoft.DataFactory/factories/pipelines@2018-06-01' = {
  parent: factory
  name: 'pl_incremental_parent'
  properties: loadJsonContent('pipelines/pl_incremental_parent.json').properties
  dependsOn: [table]
}

resource openData 'Microsoft.DataFactory/factories/pipelines@2018-06-01' = {
  parent: factory
  name: 'pl_open_data'
  properties: loadJsonContent('pipelines/pl_open_data.json').properties
}

resource fileSales 'Microsoft.DataFactory/factories/pipelines@2018-06-01' = {
  parent: factory
  name: 'pl_file_sales'
  properties: loadJsonContent('pipelines/pl_file_sales.json').properties
}

resource onSalesFile 'Microsoft.DataFactory/factories/triggers@2018-06-01' = {
  parent: factory
  name: 'tr_sales_file'
  properties: {
    type: 'BlobEventsTrigger' // deployed stopped: start it in Studio or with `az datafactory trigger start`
    typeProperties: {
      scope: storage.id
      events: ['Microsoft.Storage.BlobCreated']
      blobPathBeginsWith: '/landing/blobs/sales/'
      blobPathEndsWith: '.csv'
      ignoreEmptyBlobs: true
    }
    pipelines: [
      {
        pipelineReference: { type: 'PipelineReference', referenceName: fileSales.name }
        parameters: { file: '@triggerBody().fileName' }
      }
    ]
  }
}
