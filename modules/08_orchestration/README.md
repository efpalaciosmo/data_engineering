# Module 08 · Orchestration: DAGs, retries, backfills

> **Goal:** design pipelines as DAGs of idempotent tasks, and know the orchestrators you will meet:
> Lakeflow Jobs (Databricks), Fabric Data Factory pipelines, Azure Data Factory, and Apache Airflow
> (also available as an Apache Airflow job in Fabric and as ADF Workflow Orchestration Manager).

**Time:** ~8 h · **Runs locally** (you build a tiny orchestrator to understand what the real ones do).

## 1. Theory

### 1.1 What an orchestrator does
Dependency resolution (a DAG, topologically sorted), scheduling (cron, file arrival, table update,
continuous), retries with backoff, timeouts, parameter passing between tasks, concurrency limits,
backfills, alerting, and a run history you can debug from.

### 1.2 Design rules that separate juniors from seniors
1. **Tasks are idempotent and deterministic for a given logical date/partition.** Rerunning
   `2024-03-01` produces the same output and does not duplicate data.
2. **Parameterize by logical date**, never `now()`, so backfills work.
3. **Small, single-purpose tasks** with clear inputs/outputs; push heavy compute to Spark/SQL,
   not the orchestrator.
4. **Fail loudly, retry transient errors only.** Data-quality failures should not be retried blindly.
5. **Upstream failure propagates:** downstream tasks get `upstream_failed`/skipped, not run on stale data.
6. **Event-driven beats polling** where possible (file arrival / table update triggers).

### 1.3 The tools
| | Lakeflow Jobs | Fabric pipelines | Azure Data Factory | Airflow |
|---|---|---|---|---|
| Defined as | UI / JSON / Declarative Automation Bundles YAML | UI, JSON in git | UI, JSON in git, ARM/Bicep | Python DAGs |
| Tasks | notebook, Python wheel/script, SQL, pipeline, dbt, Run Job, If/else, For each | Copy, Notebook, Dataflow, Stored proc, Script, ForEach, If, Until, Invoke pipeline | same family as Fabric | operators |
| Triggers | schedule, file arrival, table update, continuous | schedule, storage events, Fabric events | schedule, tumbling window, storage/custom events | schedule, datasets |
| Repair/rerun | repair run (only failed tasks) | rerun from failed activity | rerun from failure | clear task |

Lakeflow Jobs extras worth knowing for DP-750 / Databricks exams: task values (`dbutils.jobs.taskValues`),
job parameters, `Run if` conditions (`ALL_SUCCESS`, `AT_LEAST_ONE_FAILED`, ...), repair runs,
serverless job compute, notifications, system tables (`system.lakeflow.job_run_timeline`).

## 2. Exercises (`exercises/mini_orchestrator.py`)
1. `topological_order(deps)` with cycle detection.
2. `run_dag(tasks, deps, max_retries)` with retries and `upstream_failed` propagation.
3. `backfill_partitions(start, end, done)` – the partitions still to run, in order.

Then: model the same DAG as a Lakeflow Job YAML (module 13 shows bundles) and as a Fabric pipeline.

## 3. Resources
- [Lakeflow Jobs](https://learn.microsoft.com/azure/databricks/jobs/) · [Run if conditions](https://learn.microsoft.com/azure/databricks/jobs/run-if) · [Repair runs](https://learn.microsoft.com/azure/databricks/jobs/repair-job-failures)
- [Fabric Data Factory pipelines](https://learn.microsoft.com/fabric/data-factory/activity-overview) · [Apache Airflow job in Fabric](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-concepts)
- [Airflow best practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- *Fundamentals of Data Engineering*, ch. 2 ("undercurrents: orchestration")

## 4. Certification mapping
DP-750 "Deploy and maintain pipelines": Lakeflow Jobs, triggers, schedules, alerts, retries, ADF vs
Jobs. DP-700: pipeline vs notebook vs Dataflow Gen2 orchestration, schedules and event triggers.
Databricks Associate §4 (Lakeflow Jobs 16%).
