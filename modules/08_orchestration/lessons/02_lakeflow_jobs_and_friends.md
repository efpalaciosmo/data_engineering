# Lesson 2 · Lakeflow Jobs, pipelines in Fabric and ADF, and Airflow

**Time:** 2.5 h · **You will be able to:** build a multi-task job with conditions and repair it, and argue which orchestrator to use.

---

## 1. Why this matters

You will meet at least two of these at work. The Databricks and Microsoft exams test Lakeflow Jobs
and Fabric pipelines in detail.

## 2. The idea

| Concept | Lakeflow Jobs | Fabric pipelines / ADF | Airflow |
|---|---|---|---|
| unit | job of tasks | pipeline of activities | DAG of operators |
| defined as | UI, JSON, bundle YAML | UI, JSON in Git, Bicep (ADF) | Python |
| pass values | task values, job parameters | activity output, parameters, variables | XCom |
| loop | For each task | ForEach, Until | dynamic task mapping |
| branch | If/else task, Run if | If, Switch, dependency conditions | branch operator, trigger rules |
| re-run failures | repair run | rerun from failed activity | clear tasks |
| time semantics | dynamic values such as the trigger time | tumbling window (ADF), schedule time | logical date built in |

## 3. Step by step

### 3.1 A job as code
```yaml
resources:
  jobs:
    nightly:
      name: nightly_sales
      max_concurrent_runs: 1
      parameters:
        - name: run_date
          default: "{{job.trigger.time.iso_date}}"
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: America/Bogota
      tasks:
        - task_key: ingest
          max_retries: 2
          min_retry_interval_millis: 60000
          notebook_task: { notebook_path: ../src/ingest.py }
        - task_key: check
          depends_on: [{ task_key: ingest }]
          notebook_task: { notebook_path: ../src/check.py }
        - task_key: has_bad_rows
          depends_on: [{ task_key: check }]
          condition_task:
            op: GREATER_THAN
            left: "{{tasks.check.values.bad_rows}}"
            right: "0"
        - task_key: tell_the_owner
          depends_on: [{ task_key: has_bad_rows, outcome: "true" }]
          notebook_task: { notebook_path: ../src/notify.py }
        - task_key: cleanup
          depends_on: [{ task_key: check }]
          run_if: ALL_DONE
          notebook_task: { notebook_path: ../src/cleanup.py }
```
No compute is named, so the tasks run on serverless compute where it is available.

### 3.2 Passing values
```python
# inside check.py
run_date = dbutils.widgets.get("run_date")
dbutils.jobs.taskValues.set(key="bad_rows", value=bad.count())
# inside a later task
n = dbutils.jobs.taskValues.get(taskKey="check", key="bad_rows", debugValue=0)
```
Task values are for small control values. Data goes to tables.

### 3.3 Run if
`ALL_SUCCESS` (default), `AT_LEAST_ONE_SUCCESS`, `NONE_FAILED`, `ALL_DONE`,
`AT_LEAST_ONE_FAILED`, `ALL_FAILED`.

### 3.4 Triggers
Schedule, **file arrival** in a Unity Catalog location, **table update**, continuous, or manual and
API. Prefer "when the data is there" over "at 6 and hope it is there".

### 3.5 Repair
**Repair run** re-runs the unsuccessful tasks and their dependents, with the same parameters. It does
not make tasks idempotent: a task that wrote half its output will write it again.

### 3.6 Choosing
| Situation | Choose |
|---|---|
| work is on Databricks | Lakeflow Jobs |
| declarative tables with quality rules, streaming | a Lakeflow pipeline, called by a job |
| copy from many sources, on-premises | Data Factory (Azure or Fabric) |
| Data Factory lands, Databricks transforms | ADF calls a Databricks job: one place owns retries |
| many systems, complex dependencies, a Python team | Airflow (also as a Fabric Apache Airflow job) |

Note the two words: a **job** orchestrates tasks; a **Lakeflow pipeline** is one declarative dataflow
that works out its own order from the table definitions.

Monitoring: the run matrix, notifications on failure and duration, and
`system.lakeflow.job_run_timeline` for reporting across jobs.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| two orchestrators both retrying | decide which one owns retries and alerts |
| no duration alert | a job stuck for hours is silent; set run time warnings and timeouts |
| passing data through task values or XCom | write a table, pass its name |
| jobs edited by hand in production | bundles ([module 13](../../13_cicd_and_iac/README.md)) |
| schedule in an ambiguous time zone | set it explicitly; use UTC for the data itself |

## 5. Recap
- Jobs, tasks, triggers; conditions and task values for control flow; repair for recovery.
- A job orchestrates; a Lakeflow pipeline declares tables.

## 6. Check yourself
1. Which `run_if` for a cleanup task that must always run?
2. What does a repair run execute?
3. Why is a file arrival trigger often better than a schedule?

<details><summary>Answers</summary>

1. `ALL_DONE`.
2. The failed and skipped tasks and what depends on them, with current task settings.
3. It runs when there is data, not before it arrives and not hours after.
</details>

## 7. Practice
1. Build the job above on Free Edition with four small notebooks. Make `check` fail once and repair it.
2. Build the same graph as a [Fabric pipeline](../../11_microsoft_fabric/lessons/02_ingest_and_transform.md)
   or an [ADF pipeline](../../17_data_factory/README.md), and list what has no direct equivalent.
