# Lesson 3 · Infrastructure as code, and releasing in Fabric

**Time:** 3 h · **You will be able to:** read and write Terraform and Bicep for a data platform, and promote Fabric items between workspaces.

---

## 1. Why this matters

A platform built by clicking cannot be reviewed, repeated or recovered. You should be able to create
an environment from nothing and delete it again.

## 2. The idea

You declare the **desired state**; the tool computes the changes. Applying twice changes nothing.

| | Terraform | Bicep |
|---|---|---|
| clouds | any, through providers (`azurerm`, `databricks`, `fabric`) | Azure |
| state | a state file you must store and lock | kept by Azure |
| preview | `terraform plan` | `az deployment group what-if` |
| apply | `terraform apply` | `az deployment group create` |

## 3. Step by step

### 3.1 The same resource twice
```hcl
resource "azurerm_storage_account" "lake" {
  name                     = "stcourselake"
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true          # Data Lake Storage Gen2
}
```
```bicep
resource lake 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'stcourselake'
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: { isHnsEnabled: true }
}
```

### 3.2 A complete example you can deploy
[Project 7's `main.bicep`](../../../projects/p7_data_factory_azure/infra/main.bicep) creates storage,
Azure SQL, a Data Factory, the role assignment between them, linked services and datasets. Read it
line by line, then:
```bash
az bicep build --file main.bicep                      # does it compile?
az deployment group what-if -g rg-demo -f main.bicep  # what would change?
```

### 3.3 Terraform workflow and state
```bash
terraform init && terraform fmt -check && terraform validate
terraform plan -out plan.bin        # review this in the pull request
terraform apply plan.bin            # apply exactly what was reviewed
```
The state file maps your code to real resources and can contain secrets: keep it in a remote backend
(a storage account) with locking and restricted access, never in Git. If someone changes a resource by
hand, the next plan shows the **drift**.

### 3.4 Releasing in Fabric
| Option | How | Fits |
|---|---|---|
| Git integration + deployment pipelines | UI promotion dev → test → prod, deployment rules change bindings | teams that live in the portal |
| Git + `fabric-cicd` | a Python library publishes item definitions, `parameter.yml` swaps ids per environment | code-first teams |
| REST APIs or the `fab` CLI | custom automation | special cases |

The warehouse schema is versioned as a **SQL database project**. See the
[`fabric_cicd`](../fabric_cicd/deploy.py) starter. Note its `unpublish_all_orphan_items`: it deletes
items missing from Git, so try it on a test workspace first.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| local state file | remote backend with locking |
| applying without reading the plan | look for `destroy` and `replace` |
| copy-pasted code per environment | one module with parameters |
| deploying without a budget alert | create the budget first, in code if possible |
| IaC and hand changes mixed | pick code; import what already exists |

## 5. Recap
- Declare, preview, apply; state is precious.
- Fabric promotes item definitions; data does not move with them.

## 6. Check yourself
1. Why review a saved plan instead of re-planning at apply time?
2. Does a Fabric deployment copy the lakehouse data to production?
3. What is drift?

<details><summary>Answers</summary>

1. The world may have changed between review and apply; the saved plan is what was approved.
2. No, only definitions. Load prod with its own pipelines.
3. Reality differing from the declared state.
</details>

## 7. Practice
Complete the TODOs in [`terraform/main.tf`](../terraform/main.tf) and run `terraform validate` (the
container has Terraform and Bicep: `make box`).
