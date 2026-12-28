# Lab 01 · Lakehouse medallion in Fabric

1. Create a workspace `de-course-dev` on your trial capacity. Create Lakehouses `lh_bronze`,
   `lh_silver`, `lh_gold` (one per layer is a common enterprise pattern; one lakehouse with schemas
   is fine too, enable *lakehouse schemas* when creating).
2. **Shortcut:** in `lh_bronze` → Files → New shortcut → choose a source you have (ADLS Gen2 with a
   SAS/org account, or another OneLake item). If you have none, upload the NYC TLC parquet sample
   (`make data` locally downloads one month) into `Files/raw/nyc_taxi/`.
3. **Notebook:** create a notebook attached to `lh_bronze`, paste `fabric_notebook_medallion.py`,
   run it. It writes `silver_trips` and `gold_daily_zone` tables.
4. Open the **SQL analytics endpoint** of `lh_gold`, write a T-SQL query on `gold_daily_zone`.
   Try an `UPDATE`: why does it fail? (read-only endpoint; writes go through Spark or the Warehouse).
5. Create a **semantic model** in Direct Lake mode on `lh_gold` and a 1-page report.
6. Run `OPTIMIZE` and `VACUUM` from the lakehouse table maintenance UI and again from a notebook
   (`spark.sql("OPTIMIZE silver_trips VORDER")`). Compare file counts in `Tables/silver_trips`.
7. Questions: when would you use a schema shortcut instead of copying? what does V-Order cost and buy?
   how would you make the notebook incremental (hint: module 06)?
