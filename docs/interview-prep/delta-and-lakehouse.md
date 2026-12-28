# Delta Lake and lakehouse questions

1. **How does Delta provide ACID on object storage?**
<details><summary>Answer</summary>
An ordered transaction log (`_delta_log`) of JSON commits with add/remove file actions plus Parquet checkpoints. Writers use optimistic concurrency (commit n+1 atomically with put-if-absent semantics); readers read a snapshot version. Data files are immutable.
</details>

2. **Implement SCD Type 2 with one MERGE.**
<details><summary>Answer</summary>
Stage the updates twice for changed keys: once with merge_key = key (matches the current row → close it), once with merge_key = NULL (never matches → insert new current row). Unchanged rows match but the update condition is false. See module 05. Or use AUTO CDC ... STORED AS SCD TYPE 2 in Lakeflow pipelines.
</details>

3. **MERGE fails with "multiple source rows matched". Why?**
<details><summary>Answer</summary>
The source has duplicate keys, so a target row would be updated ambiguously. Deduplicate the source first (latest per key by a sequence column).
</details>

4. **OPTIMIZE vs VACUUM vs Z-ORDER vs liquid clustering?**
<details><summary>Answer</summary>
OPTIMIZE compacts small files. VACUUM deletes files no longer referenced and older than retention (breaks time travel beyond it). Z-ORDER co-locates data by columns during OPTIMIZE (legacy). Liquid clustering is incremental, keys can change, and replaces partitioning + Z-order for most tables.
</details>

5. **Partition a 50 GB table by customer_id?**
<details><summary>Answer</summary>
No: high cardinality → millions of tiny files. Partition only by low-cardinality columns with ≥ ~1 GB per partition (or not at all under 1 TB). Use liquid clustering on customer_id.
</details>

6. **Change Data Feed: what and when?**
<details><summary>Answer</summary>
Row-level changes (insert, update pre/post image, delete) per commit, enabled by a table property. Use it to propagate changes incrementally to downstream tables, Vector Search indexes, or external systems instead of re-reading everything.
</details>

7. **Medallion layers: what does each guarantee?**
<details><summary>Answer</summary>
Bronze: raw, complete, replayable, with lineage metadata. Silver: cleaned, typed, deduplicated, conformed, validated; entity-level. Gold: business-level aggregates and dimensional models for consumption. Not a rule of exactly three tables; it is a contract on quality.
</details>

8. **Fabric Lakehouse or Databricks for a new project?**
<details><summary>Answer</summary>
Both are Delta lakehouses and can interoperate (shortcuts, mirroring of UC catalogs). Fabric: SaaS, capacity pricing, strong with Power BI/M365 and low-code users. Databricks: deeper engineering and ML tooling, fine-grained compute control, Unity Catalog governance across clouds. Decide on team skills, existing licences, governance needs and workload profile; many companies use both.
</details>

9. **Managed vs external tables in Unity Catalog?**
<details><summary>Answer</summary>
Managed: UC controls storage and lifecycle, eligible for predictive optimization, data removed after DROP retention. External: you manage the path; DROP removes metadata only. Default to managed unless another system must own the files.
</details>
