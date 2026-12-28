# Module 08 · Orchestration: DAGs, retries, backfills

> **Goal:** design pipelines as DAGs of idempotent tasks, and know the orchestrators you will meet:
> Lakeflow Jobs (Databricks), Fabric Data Factory pipelines, Azure Data Factory, and Apache Airflow
> (also available as an Apache Airflow job in Fabric and as ADF Workflow Orchestration Manager).

**Time:** ~8 h · **Runs locally** (you build a tiny orchestrator to understand what the real ones do).

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · DAGs, logical dates, retries, backfills](lessons/01_dags_and_idempotency.md) | design rules for any orchestrator | 2.5 h |
| [2 · Lakeflow Jobs and the others](lessons/02_lakeflow_jobs_and_friends.md) | multi-task jobs, repair, choosing a tool | 2.5 h |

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
