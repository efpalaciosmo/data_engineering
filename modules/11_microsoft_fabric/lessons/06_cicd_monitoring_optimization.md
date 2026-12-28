# Lesson 6 · Deploying, monitoring and fixing a Fabric solution

**Time:** 2.5 h · **You will be able to:** move changes from dev to prod, find out why something failed or is slow, and read capacity throttling.

---

## 1. Why this matters

Monitoring and optimisation is a third of DP-700, and it is where scenario questions live:
"the pipeline fails with X", "reports became slow after Y".

## 2. The idea

```text
develop in a feature workspace ──commit──> Git ──merge──> dev workspace
dev ──deployment pipeline──> test ──> prod          values per stage: variable library
```

## 3. Step by step

### 3.1 Git and deployment

- **Git integration** connects one workspace to one branch (Azure DevOps or GitHub). Items are
  stored as folders of text. You *commit* workspace changes and *update* the workspace from Git.
  Data is not versioned, only definitions.
- **Branch out** creates a feature workspace for a branch.
- **Deployment pipelines** copy item definitions between stage workspaces and keep references
  between them (auto-binding). Change values per stage with a **variable library** (preferred) or
  deployment rules.
- **Warehouse schema** as code: a SQL database project (`.sqlproj`), built and published with
  SqlPackage. A deploy compares the model with the target and alters what differs.
- Automation: the Fabric REST API, the `fab` CLI and the `fabric-cicd` Python library
  ([module 13](../../13_cicd_and_iac/)).

### 3.2 Where to look when something happens

| Question | Place |
|---|---|
| did last night's runs succeed? | **Monitor hub** (job runs), alerts for failures |
| why did this pipeline fail? | run details, the activity's input and output JSON |
| why is this notebook slow? | the Spark application view and Spark UI: stages, shuffle, skew |
| did the semantic model refresh? | its refresh history |
| what happens across the workspace over time? | **workspace monitoring** (an Eventhouse you query with KQL) |
| is the capacity overloaded? | **Capacity Metrics app** |

Alerts: **Activator** on events or on query results, or a Teams or email activity on the failure
path of a pipeline.

### 3.3 Typical errors

| Item | Symptom | Cause and fix |
|---|---|---|
| pipeline | Copy fails on a type | adjust the column mapping; do not switch to strings everywhere |
| pipeline | activity times out | set a realistic timeout and retry; check the source |
| Dataflow Gen2 | very slow refresh | a step breaks query folding; enable staging |
| notebook | out of memory, one task far longer | data skew or `collect()`; see [module 12](../../12_performance_and_cost/lessons/01_spark_performance.md) |
| warehouse | snapshot update conflict | two writers on one table: retry or serialise |
| SQL endpoint | new table or column missing | metadata sync still pending |
| eventhouse | rows missing after ingestion | `.show ingestion failures`: schema or mapping mismatch |
| eventstream | destination receives nothing | check data insights and runtime logs; schema changed |
| shortcut | path not found or forbidden | target moved or deleted, credential expired, no permission |

### 3.4 Optimise

| Target | Levers |
|---|---|
| lakehouse table | `OPTIMIZE` (with `VORDER` for read-heavy), Z-order or liquid clustering, `VACUUM`, avoid over-partitioning |
| pipeline | parallel `ForEach`, Copy partition options, intelligent throughput setting, copy only changes |
| warehouse | statistics, clustering, data types, set-based loads, query insights |
| eventhouse | time filters, materialized views, caching and retention policies, update policies |
| Spark | broadcast small joins, adaptive execution, right pool size, high concurrency |
| queries | read fewer columns and rows; filter before joining |

### 3.5 Capacity, smoothing and throttling

CU use is **smoothed**: interactive operations over a few minutes, background jobs over 24 hours. So
a short spike is fine, and a long overload is punished in stages:

| Overload carried | Effect |
|---|---|
| up to 10 minutes of future capacity | none |
| 10 to 60 minutes | interactive requests delayed |
| 60 minutes to 24 hours | interactive requests rejected |
| over 24 hours | background jobs rejected too |

Fixes: find the expensive item in the Capacity Metrics app, optimise or reschedule it, scale the
capacity up, or pause and resume (which bills the carried overage).

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| editing in prod | the next deployment overwrites it | change in dev, promote |
| connection strings inside items | prod reads dev data | variable library |
| no failure path in pipelines | nobody notices | alert on failure |
| `OPTIMIZE` and `VACUUM` never scheduled | reads slow down, storage grows | a maintenance job |
| scaling the capacity before looking | same problem, bigger bill | Capacity Metrics first |

## 5. Recap

- Git versions definitions; deployment pipelines promote them; variable libraries hold per-stage values.
- Monitor hub for runs, workspace monitoring for history, Capacity Metrics for cost.
- Long overload throttles: interactive first, then everything.

## 6. Check yourself

1. After deploying to test, a notebook still reads the dev lakehouse. What was missing?
2. Reports are rejected at 10:00 although nothing heavy runs at 10:00.
3. You want to query all failed operations of the last week across the workspace.

<details><summary>Answers</summary>

1. A per-stage value: variable library or a deployment rule for the default lakehouse.
2. Accumulated overload from earlier background jobs, spread by smoothing. Check the Capacity Metrics app.
3. Enable workspace monitoring and query its database with KQL.
</details>

## 7. Practice

[Lab 05](../labs/lab05_cicd_and_monitoring.md), then
[project 5](../../../projects/p5_fabric_end_to_end/README.md).
