# Lesson 2 · Parameters, expressions, control flow and metadata-driven pipelines

**Time:** 2.5 h · **You will be able to:** write dynamic content, chain activities by outcome, loop and branch, and build one pipeline that loads any number of tables.

---

## 1. Why this matters

"We have 200 tables, do we build 200 pipelines?" is the classic interview question. The answer uses
everything here: parameters, `Lookup`, `ForEach` and a control table.

## 2. The idea

Any property can be an **expression** instead of a constant. It starts with `@`, or sits inside a string
as `@{...}`.

| Expression | Gives |
|---|---|
| `@pipeline().parameters.since` | a parameter |
| `@activity('Tables').output.value` | all rows of a Lookup |
| `@activity('Old').output.firstRow.watermark` | one value |
| `@item().table_name` | a field of the current ForEach item |
| `@concat('stg_', item())` | a built string |
| `SELECT * FROM @{item()}` | interpolation inside text |
| `@@pipeline` | a literal `@` |

**Parameters** are set from outside and cannot change during a run. **Variables** can change, are global
to the pipeline and have no number type you can increment in place.

## 3. Step by step

### 3.1 Parameters and interpolation

```python run
from de_course.adf import evaluate

context = {"parameters": {"since": "2024-05-01", "tables": ["a", "b"]}, "variables": {}, "activities": {},
           "pipeline": "demo", "run_id": "1", "now": None}
print(evaluate("SELECT * FROM orders WHERE order_ts >= '@{pipeline().parameters.since}'", context))
print(evaluate("@length(pipeline().parameters.tables)", context))
print(evaluate("@concat('raw/', toUpper(pipeline().parameters.tables[0]))", context))
```

<!-- result -->
```text
SELECT * FROM orders WHERE order_ts >= '2024-05-01'
2
raw/A
```
<!-- /result -->

### 3.2 Control flow activities

| Activity | Does | Remember |
|---|---|---|
| `Lookup` | reads rows into the pipeline | max **5,000 rows** and 4 MB |
| `ForEach` | runs activities per item | parallel by default, `batchCount` up to **50** (default 20) |
| `If Condition`, `Switch` | branches | |
| `Until` | repeats until true | set a timeout |
| `Filter` | keeps matching array items | |
| `Execute Pipeline` (Fabric: Invoke pipeline) | calls another pipeline | the way to nest loops |
| `Set variable`, `Append variable` | changes a variable | **not inside a parallel ForEach** |

Two limits interviewers like: a `ForEach` **cannot be nested** inside another `ForEach` or `Until`, and
variables are not safe in parallel loops. Both are solved with a child pipeline.

### 3.3 Dependencies: success, failure, completion, skip

```text
CopyOrders --Succeeded--> RefreshGold
           --Failed-----> SendAlert
           --Completed--> WriteAudit      (runs after success or failure)
           --Skipped----> (when CopyOrders itself never ran)
```

Several dependencies on one activity are combined with **AND**: an alert that depends on the failure of
two activities only runs when both fail.

### 3.4 The metadata-driven pattern

A control table says what to load; the pipeline reads it and loops.

```python run
from de_course.adf import Runner, course_database

runner = Runner(course_database())
for row in runner.query("SELECT * FROM ctl_tables"):
    print(row)
```

<!-- result -->
```text
{'table_name': 'customers', 'load_type': 'full', 'key_column': 'customer_id', 'enabled': True}
{'table_name': 'products', 'load_type': 'full', 'key_column': 'product_id', 'enabled': True}
{'table_name': 'orders', 'load_type': 'incremental', 'key_column': 'order_id', 'enabled': True}
{'table_name': 'payments', 'load_type': 'full', 'key_column': 'payment_id', 'enabled': False}
```
<!-- /result -->

```text
Lookup control table  ->  ForEach row  ->  Switch on load_type  ->  Copy (full)
                                                              ->  Copy (upsert) + watermark
```

Adding a table is an `INSERT` into the control table, with no deployment. Real control tables also hold
the source schema, the watermark column, the target path and an `enabled` flag.

### 3.5 ForEach in action

```python run
pipeline = {"name": "pl_loop", "properties": {
    "parameters": {"tables": {"type": "Array", "defaultValue": ["customers", "products"]}},
    "activities": [{"name": "Each", "type": "ForEach", "typeProperties": {
        "items": "@pipeline().parameters.tables",
        "activities": [{"name": "Count", "type": "Lookup", "typeProperties": {
            "source": {"sqlReaderQuery": "SELECT '@{item()}' AS name, count(*) AS n FROM @{item()}"}}}],
    }}],
}}
run = runner.run(pipeline)
for a in run.activities:
    print(a.name, a.status, a.output.get("firstRow", a.output))
```

<!-- result -->
```text
Count Succeeded {'name': 'customers', 'n': 10}
Count Succeeded {'name': 'products', 'n': 8}
Each Succeeded {'count': 2}
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `Lookup` over a huge table | silently only 5,000 rows | page it, or loop through a child pipeline |
| `SetVariable` in a parallel loop | values overwrite each other | sequential loop, or a child pipeline |
| forgetting quotes around an interpolated date | invalid SQL | `'@{...}'` |
| building SQL from untrusted parameters | SQL injection | restrict values to a control table |
| everything in one giant pipeline | hard to test and rerun | a parent that orchestrates small children |

## 5. Recap

- `@` expressions make pipelines generic; `@{}` interpolates.
- Lookup + ForEach + control table = load anything.
- Outcomes (succeeded, failed, completed, skipped) drive the graph.
- Nesting and parallel variables need child pipelines.

## 6. Check yourself

1. How do you load 200 tables from one database?
2. Why does your counter variable show a random value after a ForEach?
3. How do you loop over folders and, inside each, over files?

<details><summary>Answers</summary>

1. A control table, a Lookup, a parallel ForEach with a parameterised Copy, and a watermark per table.
2. Variables are global to the pipeline and the iterations run in parallel.
3. The outer ForEach calls a child pipeline that holds the inner ForEach.
</details>

## 7. Practice

`exercises/easy/e02_copy_many_tables.json`, `exercises/easy/e03_skip_when_empty.json`,
`exercises/medium/m02_metadata_driven.json`.
