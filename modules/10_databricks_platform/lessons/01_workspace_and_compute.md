# Lesson 1 · The platform: architecture, compute and where your code runs

**Time:** 2 h · **You will be able to:** explain what runs in Databricks' account and in yours, pick compute for a workload, and say why a cluster is expensive or slow to start.

---

## 1. Why this matters

"Which compute would you use for this?" is asked in the Associate, the Professional, DP-750 and most
interviews. A wrong default is also the most common source of a surprising bill.

## 2. The idea

```text
Account
 └─ Unity Catalog metastore (one per region)
 └─ Workspaces ──── control plane: UI, jobs scheduler, notebooks (managed by Databricks)
                └── compute plane: where data is processed (serverless, or VMs in your subscription)
Data: Delta tables and files in your cloud storage (ADLS Gen2 on Azure)
```

Storage and compute are separate: stopping a cluster loses nothing, and many clusters can read one table.

## 3. Step by step

### 3.1 Compute types

| Compute | Use for | Notes |
|---|---|---|
| **serverless** (notebooks, jobs, pipelines) | the default for new work | starts in seconds, no sizing; Spark Connect, so no RDDs or `sparkContext` |
| **job compute** (classic) | scheduled production jobs that need special VMs, libraries or init scripts | created for the run, then terminated; cheaper than all-purpose |
| **all-purpose** (classic) | interactive work shared by a team | the most expensive per hour; set auto-termination |
| **SQL warehouse** | SQL, BI, dashboards | Photon, query history, scales by number of clusters |

Classic compute has an **access mode**: *standard* (shared by many users, Unity Catalog enforced) or
*dedicated* (one user or group, needed for some ML and RDD workloads).

### 3.2 Sizing classic compute

| Choice | Guidance |
|---|---|
| driver and workers | the driver only coordinates; do not `collect()` large data to it |
| memory optimised | wide joins and aggregations that spill |
| compute optimised | CPU heavy parsing and narrow transformations |
| autoscaling | for variable batch load; streaming prefers a fixed size or pipeline autoscaling |
| spot instances | workers yes, driver no |
| **Photon** | vectorised engine: faster SQL and DataFrame work at a higher rate per hour |
| **cluster policy** | limits what users can create: the main cost guardrail |

### 3.3 Databricks Runtime

A runtime is a tested bundle of Spark, Delta and libraries. Use an **LTS** version for production and
upgrade on purpose. Libraries go on compute (classic) or in the environment settings (serverless).

### 3.4 Where files live

| Place | Use |
|---|---|
| Unity Catalog **tables** | structured data |
| **volumes** `/Volumes/<catalog>/<schema>/<volume>/` | landing files, libraries, any non-tabular data |
| workspace files and Git folders | code |
| DBFS root and mounts | legacy: do not use for new work |

### 3.5 Secrets

```python
password = dbutils.secrets.get(scope="kv-sales", key="sql-password")
```

On Azure a secret scope can be backed by **Key Vault**. For storage access, prefer Unity Catalog
storage credentials with a managed identity over keys in code.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| scheduled jobs on all-purpose compute | paying the highest rate | job compute or serverless |
| no auto-termination | idle cluster billed overnight | policy that enforces it |
| `collect()` or `toPandas()` on a big table | driver runs out of memory | aggregate first, or write to a table |
| `sparkContext` or RDD code on serverless | fails | use DataFrames |
| keys pasted in notebooks | leaked secrets | secret scopes, managed identity |

## 5. Recap

- Control plane is managed; data stays in your storage; compute comes and goes.
- Serverless by default, job compute for special needs, warehouses for SQL.
- Cost control: policies, auto-termination, the right compute type, tags.

## 6. Check yourself

1. A nightly ETL runs on an all-purpose cluster. What do you change and why?
2. Why does stopping a cluster not delete your tables?
3. One stage spills to disk. What can you change in the compute?

<details><summary>Answers</summary>

1. Move it to job compute or serverless: isolated, cheaper, terminated when the job ends.
2. Storage and compute are separate; tables live in cloud storage and are registered in Unity Catalog.
3. More memory per core (memory optimised) or more partitions; first check skew and whether the query
   reads more than it needs.
</details>

## 7. Practice

Do `labs/lab01_unity_catalog.py` in Databricks Free Edition.
