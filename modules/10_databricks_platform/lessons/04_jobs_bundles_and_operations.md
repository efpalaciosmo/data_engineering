# Lesson 4 · Lakeflow Jobs, bundles and operating in production

**Time:** 2.5 h · **You will be able to:** orchestrate tasks with dependencies and parameters, repair a failed run, ship code with bundles, and debug a slow or failed job.

---

## 1. Why this matters

Production is where interviews go after the coding round: scheduling, failure, deployment, monitoring.

## 2. The idea

A **job** is a graph of **tasks** (notebook, Python, SQL, pipeline, dbt, another job) with compute,
parameters, a trigger and notifications.

## 3. Step by step

### 3.1 Job features to know by name

| Feature | Use |
|---|---|
| task dependencies, **run if** | run a cleanup or alert after failures |
| **task values** | pass a small value from one task to the next |
| **for each** task | run one task per item, with a concurrency limit |
| **if/else** task | branch on a condition |
| **repair run** | rerun only the failed and skipped tasks |
| triggers | schedule, file arrival, table update, continuous |
| retries, timeouts, duration warnings | survive transient errors, notice hangs |
| queueing and maximum concurrent runs | avoid overlapping runs |

```python
dbutils.jobs.taskValues.set(key="rows", value=1250)                         # in task "ingest"
rows = dbutils.jobs.taskValues.get(taskKey="ingest", key="rows", default=0)  # in a later task
```

### 3.2 Bundles

**Declarative Automation Bundles** (formerly Databricks Asset Bundles) describe jobs, pipelines and
their code as files in Git.

```yaml
bundle:
  name: sales_etl

resources:
  jobs:
    daily:
      name: sales_daily
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ./src/ingest.py
        - task_key: transform
          depends_on: [{ task_key: ingest }]
          notebook_task:
            notebook_path: ./src/transform.py

targets:
  dev:
    mode: development
    default: true
  prod:
    mode: production
```

```bash
databricks bundle validate
databricks bundle deploy -t dev
databricks bundle run -t dev daily
```

The course container includes the Databricks CLI. In CI, deploy with a service principal.

### 3.3 Debugging a slow or failing job

1. **Run page:** which task failed or got slower.
2. **Query profile or Spark UI:** longest stage; bytes read; shuffle size.
3. Look for **skew** (max task time far above the median), **spill**, **small files**, a lost broadcast.
4. **Logs:** driver for application errors, executor for out of memory.
5. Fix one thing and measure again.

### 3.4 Data quality and observability

Expectations in pipelines, constraints on tables, **data quality monitoring** on important tables, and
system tables for job history and cost.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| one giant notebook | a failure restarts everything | one task per step, repair runs |
| non-idempotent task with retries | duplicates | `MERGE` or `replaceWhere` |
| editing jobs in the production UI | drift from Git | deploy from bundles |
| hard-coded catalog names | dev writes into prod | parameters per target |
| large data in task values | failure | write a table and pass its name |

## 5. Recap

- Tasks, dependencies, parameters, repair.
- Idempotent tasks make retries safe.
- Bundles + CI + service principal = reproducible releases.
- Debug from the run page down to the stage.

## 6. Check yourself

1. The fourth of five tasks failed. How do you finish the run?
2. How does the same code write to `dev` and `prod` catalogs?
3. A job doubled its runtime with the same data volume. First three checks?

<details><summary>Answers</summary>

1. Fix the cause and **repair run**: only the failed and downstream tasks execute.
2. A variable or parameter per bundle target, used to build table names.
3. Small files in the sources, a changed plan (broadcast lost, skew), and compute or runtime changes.
</details>

## 7. Practice

`labs/lab04_jobs_and_sql.md`, then project 4.
