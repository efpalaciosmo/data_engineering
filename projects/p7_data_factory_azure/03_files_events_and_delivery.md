# Data Factory project 3 · Files, events, alerts and delivery

A store drops a sales file into the landing zone. It must be loaded once, then archived; a malformed
file must be set aside and someone told.

## Acceptance criteria
- [ ] Uploading `sales/<anything>.csv` to the `landing` container runs the pipeline by itself.
- [ ] A good file is in `dw.sales` and moved to `archive/yyyy/MM/dd/`.
- [ ] Uploading the same content again does not duplicate rows.
- [ ] A file with the wrong number of columns goes to `rejected/` and the run fails.
- [ ] A failed run sends you an e-mail.
- [ ] The factory is in Git, and a change reaches a second factory without clicking in it.

## Step 1 · `pl_file_sales`
Parameter `file`. The folder is always `sales`.

1. **Get metadata** on `ds_landing_csv`: `columnCount`, `size`.
2. **If condition** `@equals(activity('Metadata').output.columnCount, 5)`.
3. True: **Copy** into `stg.sales`, pre-copy script deleting the rows of this file name, with an
   *additional column* `file_name`; **stored procedure** `dw.usp_merge_sales`; **Copy** (binary) to
   `archive/...`; **Delete** the original.
4. False: copy to `rejected/`, delete, **Fail** with a message naming the file.

Delete only after the copy succeeded. Test with `sample/sales_2027-01-05.csv`
and `sample/sales_bad.csv` (in the project folder) uploaded through the portal (storage → containers →
landing → add directory `sales` → upload).

## Step 2 · The trigger
*Add trigger* → **Storage events**: this storage account, path begins with `/landing/blobs/sales/`,
ends with `.csv`, *ignore empty blobs*; pass `@triggerBody().fileName` to `file`. **Publish**: a
trigger does nothing until it is published and started. It needs the Event Grid provider registered
(see the [setup](README.md#deploy)).

Why does the pipeline use the file name from the trigger instead of listing the folder? What would
happen if two files arrived at once with the second design?

## Step 3 · Alerts and monitoring
- Factory → **Alerts** → new alert rule on *Failed pipeline runs*, action group with your e-mail.
- **Diagnostic settings** → send pipeline and activity runs to a Log Analytics workspace if you want
  history beyond 45 days (this adds cost).
- In **Monitor**, open a run's **consumption** and note the activity runs and DIU-hours.

## Step 4 · Delivery
1. Studio → *Set up code repository*: a **new private GitHub repository**, not this course repo.
   Work in a branch, merge to `main`, then **Publish** (or export the ARM template from Manage).
2. Deploy a second factory into another resource group with `infra/main.bicep`
   (`prefix=<initials>t`), and deploy your pipelines to it from the exported template or your own
   Bicep, as [pipelines.bicep](../../solutions/p7_data_factory_azure/pipelines.bicep) does.
3. Note what differs between environments (names, connections, trigger state) and how each is passed
   in. Triggers are stopped before a deployment and started after it.
4. Automate it with GitHub Actions and federated credentials, no stored secrets
   ([module 13](../../modules/13_cicd_and_iac/)).

## Optional · On-premises sources
A **self-hosted integration runtime** lets the factory reach a database on your network without
opening inbound ports: Manage → Integration runtimes → *Self-hosted*. It runs only on Windows, so
you need a Windows machine or VM; with one, install it, register it with the key, and copy from a
local SQL Server Express into the lake.
