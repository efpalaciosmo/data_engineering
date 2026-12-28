# Lab 02 · Data Factory in Fabric: pipelines, Dataflow Gen2, Copy job

1. **Parameterized pipeline** `pl_ingest_daily` with parameter `run_date` (string):
   - *Lookup* activity reading a small control table (`config_sources`: source path, target table, active flag).
   - *ForEach* over the lookup output (sequential = false, batch count 4) containing a *Copy data* activity
     whose source path and target table use `@item().source_path` and `@item().target_table`.
   - After the ForEach, a *Notebook* activity running the silver notebook with base parameter
     `run_date = @pipeline().parameters.run_date` (mark a notebook cell as a *parameter cell*).
   - On failure of the notebook, an *Office 365 Outlook* or *Teams* activity (or just a *Fail* activity).
2. Add a **schedule** and a **storage event trigger** (file created in a OneLake folder). Note the difference.
3. **Dataflow Gen2:** build a dataflow that reads a CSV of zone names, trims/cleans columns,
   merges with the gold table, and writes to the Warehouse (output destination). Turn on staging and
   explain what *fast copy* changes.
4. **Copy job:** configure an incremental copy from a sample Azure SQL DB (or any SQL source you have)
   with a watermark column. Compare with your hand-written watermark extraction in module 06.
5. Decision exercise (write the answers in your notes): for each scenario pick pipeline, Dataflow Gen2,
   notebook, Copy job, shortcut or mirroring, and justify:
   a) 2 TB of Parquet already in ADLS Gen2 that analysts need to query today;
   b) an Azure SQL DB whose changes must appear in OneLake within minutes;
   c) a business analyst cleaning 50k Excel rows weekly;
   d) complex JSON flattening with dedup across 300 million rows;
   e) nightly load from 40 on-prem tables through a gateway with a control table.
   Suggested answers in `solutions/11_microsoft_fabric/solutions.md`.
