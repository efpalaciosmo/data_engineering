# Module 11 · Suggested answers

## Lab 02, decision exercise
a) **Shortcut** to ADLS Gen2: no copy, available today; add a Spark job later if you need to reshape it.
b) **Mirroring** (Azure SQL DB → OneLake near real time). Copy job incremental if mirroring is not available for that source.
c) **Dataflow Gen2**: low code, small volume, analyst-owned.
d) **Spark notebook**: complex logic and large volume, testable code.
e) **Pipeline** with Lookup → ForEach → Copy through the on-premises data gateway, metadata-driven by the control table; a notebook after it for transformations.

## Lab 01 questions
- Shortcut instead of copy: the source is authoritative and already Delta/Parquet, you need one copy for governance and cost, or another team owns it. Copy when you must reshape it, need different retention, or the source is slow/unreliable.
- V-Order: write-time sort and encoding (≈ some write overhead) that makes reads by the SQL endpoint and Power BI Direct Lake much faster. Keep it on for tables read by BI; consider off for write-heavy staging tables.
- Incremental: track processed files (module 06) or use Structured Streaming with `trigger(availableNow=True)` on `Files/raw`, then MERGE into silver.

## Lab 03 questions
The SQL analytics endpoint is read-only T-SQL over lakehouse Delta tables (written by Spark); the Warehouse owns its tables and supports full T-SQL DML and transactions. Warehouse RLS applies to T-SQL queries; someone with access to the underlying files through Spark or OneLake could bypass it, which is why you restrict workspace roles and use OneLake security roles to control file/table access consistently across engines.
