# Lesson 1 · Data Factory building blocks: pipelines, activities, connections and runtimes

**Time:** 2 h · **You will be able to:** name the parts of Azure Data Factory and Fabric Data Factory, say what runs where, and write and run your first Copy activity as JSON.

---

## 1. Why this matters

Data Factory is how most Azure companies move data and schedule work. Interviews start with "what is a
linked service, a dataset, an integration runtime?" and continue with "how would you load 200 tables?".
It appears in DP-700 (as Fabric pipelines) and in almost every Azure data engineer job.

## 2. The idea

Data Factory is an **orchestrator and a copy engine**. It moves data and calls other compute; heavy
transformation happens elsewhere (Databricks, Spark, SQL) or in data flows.

| Concept | Azure Data Factory (ADF) | Fabric Data Factory |
|---|---|---|
| connection to a system | **linked service** | **connection** |
| a named table or file | **dataset** | no datasets: set inside the activity |
| a step | **activity** | activity |
| a graph of steps | **pipeline** | pipeline |
| compute that moves data | **integration runtime** (IR) | managed for you; on-premises data gateway |
| visual transformations | mapping data flow | Dataflow Gen2 |
| starting a pipeline | **trigger** | schedule or event trigger |
| release | publish, ARM templates | save, Git integration, deployment pipelines |

### Integration runtimes (ADF)

| IR | Use it for |
|---|---|
| **Azure** | cloud to cloud copy and data flows |
| **Self-hosted** | on-premises or private network sources: you install it on your own machine |
| **Azure-SSIS** | running existing SSIS packages |

## 3. Step by step

### 3.1 The course runner

There is no local Azure Data Factory, so this module ships a small runner (`src/de_course/adf.py`)
that executes the same JSON shape on DuckDB: activities, expressions, dependencies, retries and the
rules for success and failure. It is a subset for learning, not the service. Lab work in the portal is
still needed.

### 3.2 A pipeline is JSON

```python run
from de_course.adf import Runner, course_database

pipeline = {
    "name": "pl_copy_customers",
    "properties": {
        "activities": [
            {
                "name": "CopyCustomers",
                "type": "Copy",
                "typeProperties": {
                    "source": {"type": "AzureSqlSource",
                               "sqlReaderQuery": "SELECT * FROM customers WHERE country = 'CO'"},
                    "sink": {"type": "AzureSqlSink", "tableOption": "autoCreate"},
                },
                "inputs": [{"referenceName": "ds_source", "type": "DatasetReference"}],
                "outputs": [{"referenceName": "ds_sink", "type": "DatasetReference",
                             "parameters": {"table": "stg_customers"}}],
            }
        ]
    },
}

runner = Runner(course_database())
run = runner.run(pipeline)
print(run.status, run.activities[0].output)
```

<!-- result -->
```text
Succeeded {'rowsRead': 4, 'rowsCopied': 4}
```
<!-- /result -->

- `typeProperties` configures the activity; `source` and `sink` say how to read and write.
- `inputs` and `outputs` reference **datasets**. Here the runner reads the sink table name from the
  dataset parameter.

### 3.3 Run it again

```python run
runner.run(pipeline)
print(runner.query("SELECT count(*) AS rows, count(DISTINCT customer_id) AS customers FROM stg_customers"))
```

<!-- result -->
```text
[{'rows': 8, 'customers': 4}]
```
<!-- /result -->

A Copy activity **appends** by default, so a rerun duplicated every row. Make loads safe to repeat:

| Option | Use |
|---|---|
| `preCopyScript` | delete or truncate the target slice before writing |
| `writeBehavior: upsert` with `upsertSettings.keys` | update existing keys, insert new ones |

```python run
pipeline["properties"]["activities"][0]["typeProperties"]["sink"]["preCopyScript"] = "DELETE FROM stg_customers"
runner.run(pipeline)
print(runner.query("SELECT count(*) AS rows FROM stg_customers"))
```

<!-- result -->
```text
[{'rows': 4}]
```
<!-- /result -->

### 3.4 What the Copy activity has in real life

| Setting | Effect |
|---|---|
| **DIUs** (data integration units) | power of one copy on the Azure IR |
| **parallel copies** | number of readers and writers |
| **partition option** | read a large SQL table in ranges |
| **staging** | go through Blob storage, for example to load a warehouse with `COPY INTO` |
| **fault tolerance** | skip and log incompatible rows |
| **mapping** | rename and convert columns |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| transforming row by row in pipelines | slow and costly | push transformation to SQL or Spark |
| one pipeline per table | hundreds of copies to maintain | parameters and metadata (lesson 2) |
| secrets typed into linked services | leaked credentials | managed identity, or Key Vault references |
| append without a cleanup step | duplicates after a retry | pre-copy script or upsert |

## 5. Recap

- Linked service = how to connect; dataset = which data; activity = what to do; pipeline = the order.
- The IR is the compute: Azure, self-hosted or SSIS. Fabric hides it and uses a gateway on premises.
- Copy appends unless you tell it otherwise.

## 6. Check yourself

1. Difference between a linked service and a dataset?
2. The source is a SQL Server inside the company network. Which IR?
3. What did Fabric remove compared with ADF?

<details><summary>Answers</summary>

1. The linked service holds the connection (server, authentication); the dataset names one table or
   folder reached through it, and can take parameters.
2. A self-hosted IR (in Fabric, the on-premises data gateway).
3. Datasets, integration runtime management and the publish step; connections replace linked services.
</details>

## 7. Practice

`exercises/easy/e01_copy_new_orders.json`.
