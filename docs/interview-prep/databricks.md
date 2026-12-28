# Databricks interview questions

Lessons in [module 10](../../modules/10_databricks_platform/).

1. **Control plane and compute plane?**
<details><summary>Answer</summary>
The control plane (UI, scheduler, Unity Catalog service) is run by Databricks. The compute plane processes the data: serverless in Databricks' account, or classic VMs in your subscription. Data stays in your storage.
</details>

2. **Job compute, all-purpose compute, SQL warehouse, serverless: when?**
<details><summary>Answer</summary>
Serverless by default; job compute for scheduled work with special needs; all-purpose for shared interactive work; SQL warehouses for SQL and BI.
</details>

3. **What is Unity Catalog?**
<details><summary>Answer</summary>
One governance layer across workspaces: catalog.schema.object, privileges, external locations, lineage, audit, masks and filters.
</details>

4. **What do you need to grant so that a group can read a table?**
<details><summary>Answer</summary>
USE CATALOG on the catalog, USE SCHEMA on the schema and SELECT on the table, or inherited from a higher level.
</details>

5. **Managed or external table?**
<details><summary>Answer</summary>
Managed by default: the catalog controls storage and can optimise it, and DROP removes the data. External when other engines own the files; DROP removes only the metadata.
</details>

6. **How does Auto Loader work?**
<details><summary>Answer</summary>
A structured streaming source that records processed files in a checkpoint, tracks the schema in a schema location, rescues values that do not fit, and discovers files by listing or file events.
</details>

7. **Streaming table or materialized view?**
<details><summary>Answer</summary>
A streaming table processes new rows of append-only sources once. A materialized view holds the result of a query and is refreshed, incrementally when possible.
</details>

8. **What are expectations?**
<details><summary>Answer</summary>
Data quality rules on a pipeline dataset: warn and keep, drop the row, or fail the update. Their counts are recorded in the event log.
</details>

9. **How do you handle CDC with SCD type 2?**
<details><summary>Answer</summary>
AUTO CDC with keys, a sequence column and stored_as_scd_type=2, or a MERGE where changed rows are staged twice and the source is deduplicated by sequence.
</details>

10. **OPTIMIZE, VACUUM, liquid clustering?**
<details><summary>Answer</summary>
OPTIMIZE compacts files; VACUUM deletes unreferenced files older than the retention (7 days) and limits time travel; liquid clustering keeps data organised by changeable keys, replacing partitioning and Z-order for most tables.
</details>

11. **How do you deploy jobs across environments?**
<details><summary>Answer</summary>
Declarative Automation Bundles (formerly Asset Bundles) in Git, one target per environment, deployed by CI with a service principal.
</details>

12. **A job got slow. What do you do?**
<details><summary>Answer</summary>
Run page, then query profile or Spark UI: longest stage, bytes read, shuffle, spill, task time skew, small files. Change one thing and measure.
</details>
