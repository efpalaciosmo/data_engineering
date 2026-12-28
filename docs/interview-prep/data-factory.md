# Data Factory interview questions

Practise the pipelines in [module 17](../../modules/17_data_factory/).

1. **What are linked services, datasets, activities and pipelines?**
<details><summary>Answer</summary>
A linked service is a connection; a dataset names a table or files reached through it; an activity is one step; a pipeline is the graph of activities. Fabric replaces linked services with connections and has no datasets.
</details>

2. **Which integration runtimes exist and when do you need a self-hosted one?**
<details><summary>Answer</summary>
Azure, self-hosted and Azure-SSIS. Self-hosted when the source or sink is on premises or in a private network the Azure IR cannot reach.
</details>

3. **How do you copy 200 tables?**
<details><summary>Answer</summary>
A control table (source, target, load type, key, watermark, enabled), a Lookup, a ForEach with a parameterised Copy, a child pipeline if it needs variables or nested loops, and logging of row counts.
</details>

4. **How do you implement an incremental load?**
<details><summary>Answer</summary>
Watermark: read the old value, take the new maximum, copy the bounded window, upsert, save the watermark after success. It misses deletes; use CDC for those.
</details>

5. **Limits of Lookup and ForEach?**
<details><summary>Answer</summary>
Lookup returns at most 5,000 rows and 4 MB. ForEach runs at most 50 iterations in parallel (20 by default), cannot be nested, and pipeline variables are not safe inside a parallel loop.
</details>

6. **Parameters, variables, global parameters?**
<details><summary>Answer</summary>
Parameters are set by the caller and fixed during a run; variables change during a run and are global to it; global parameters are factory-wide constants, often set per environment.
</details>

7. **A copy failed but the pipeline shows Succeeded. Why?**
<details><summary>Answer</summary>
Success is judged on leaf activities. With only an on-failure path, a successful handler makes the run succeed. Add a Fail activity after logging.
</details>

8. **Schedule trigger or tumbling window?**
<details><summary>Answer</summary>
A schedule fires at clock times. A tumbling window keeps state per interval, passes window start and end, retries, backfills and can depend on other windows.
</details>

9. **How do you make a pipeline safe to rerun?**
<details><summary>Answer</summary>
Make writes idempotent: delete the window first (pre-copy script), upsert on a key, or overwrite a partition. Take the window from parameters, never from the current time.
</details>

10. **How do you move a factory from dev to production?**
<details><summary>Answer</summary>
Git on the dev factory, pull requests, an ARM template built by the pipeline, deployment with per-environment parameters, triggers stopped and restarted around it. In Fabric: Git integration and deployment pipelines or fabric-cicd.
</details>

11. **How do you improve a slow copy?**
<details><summary>Answer</summary>
Find the slow side in the activity details. Then: partitioned reads, more parallel copies and DIUs, fewer small files, staging for warehouse loads, and only copying what changed.
</details>

12. **Data Factory or Databricks for transformations?**
<details><summary>Answer</summary>
Data Factory to move data and orchestrate; Databricks or Spark for heavy joins and business logic that needs code and tests. Data flows cover simple low-code cases.
</details>
