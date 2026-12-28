# Lesson 4 · Errors, monitoring, triggers, CI/CD and interview questions

**Time:** 2 h · **You will be able to:** handle failures without hiding them, find why a pipeline failed, choose a trigger and move pipelines between environments.

---

## 1. Why this matters

Seniority shows in this part: anyone can copy a table, fewer can say what happens at 3 a.m. when it fails.

## 2. The idea

A run succeeds only if **every leaf activity succeeded**. When a leaf was skipped, Data Factory judges
its parent instead. That rule decides whether your error handling hides the failure.

| Pattern | Shape | If the main activity fails, the pipeline |
|---|---|---|
| try / catch | only an *on failure* path | **succeeds** (if the handler succeeds) |
| if / else | *on success* and *on failure* paths | fails |
| log and rethrow | on failure: log, then `Fail` | fails, and the log is written |

## 3. Step by step

### 3.1 See the rule

```python run
from de_course.adf import Runner, course_database

def step(name, kind="Wait", after=None, when="Succeeded", **props):
    depends = [{"activity": after, "dependencyConditions": [when]}] if after else []
    return {"name": name, "type": kind, "dependsOn": depends, "typeProperties": props}

def run(*activities):
    result = Runner(course_database()).run({"name": "demo", "properties": {"activities": list(activities)}})
    print(result.statuses(), "->", result.status)

run(step("Load", "Fail", message="boom"), step("OnError", after="Load", when="Failed"))
run(step("Load", "Fail", message="boom"), step("OnError", after="Load", when="Failed"),
    step("Next", after="Load"))
```

<!-- result -->
```text
{'Load': 'Failed', 'OnError': 'Succeeded'} -> Succeeded
{'Load': 'Failed', 'OnError': 'Succeeded', 'Next': 'Skipped'} -> Failed
```
<!-- /result -->

The first pipeline **succeeds** although the load failed: nobody gets an alert.

### 3.2 Retries and timeouts

Every activity has a policy: `retry`, `retryIntervalInSeconds` (30 by default) and `timeout` (12 hours
by default, which is usually too long). Retry transient errors only, and only when the activity is safe
to repeat.

### 3.3 Triggers

| Trigger | Starts when | Good for |
|---|---|---|
| **schedule** | wall-clock times | nightly loads; many pipelines per trigger |
| **tumbling window** | fixed contiguous windows | backfill, window dependencies, state per window; one pipeline |
| **storage event** | a file is created or deleted | files that arrive at unpredictable times |
| **custom event** | an Event Grid event | application events |

### 3.4 Monitoring

- The monitor view shows each run, each activity, its input, output, duration and error. Read the
  **input** to see what an expression became.
- Rerun from the failed activity instead of from the start.
- Send diagnostics to Log Analytics and alert on failed runs. In Fabric use the Monitoring hub.
- Log row counts and watermarks to your own table: it answers "was yesterday's load complete?".

### 3.5 CI/CD

| | ADF | Fabric |
|---|---|---|
| source control | Git on the factory, work on branches | workspace Git integration |
| release | publish or a build step that generates ARM templates, then deploy | deployment pipelines or `fabric-cicd` |
| per environment | ARM parameters, global parameters | variable libraries, deployment rules |

Only the development factory is connected to Git. Test and production receive deployments.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| failure path without rethrow | green runs over broken data | add a `Fail` activity |
| editing production by hand | the next release overwrites it | deploy from Git |
| retrying a non-idempotent load | duplicates | pre-copy script or upsert |
| no timeout | a hung run blocks the next ones | set a realistic timeout |
| same secrets in every environment | dev can write to prod | Key Vault and identity per environment |

## 5. Recap

- Success is judged on leaves; rethrow after logging.
- Retry what is transient and repeatable.
- Tumbling windows for stateful, backfillable loads; events for files.
- Release from Git, with parameters per environment.

## 6. Check yourself

1. A copy failed but the pipeline shows Succeeded. Why?
2. How do you promote a factory from dev to production?
3. A nightly pipeline got three times slower. What do you check?
4. ADF or Databricks for a transformation joining two billion-row tables?

<details><summary>Answers</summary>

1. The only path after it is *on failure* and that handler succeeded.
2. Git on dev, pull request, build the ARM template, deploy it with environment parameters; stop and
   restart triggers around the deployment.
3. Activity durations; queue time against run time; rows and bytes read; source throttling; copy DIUs
   and partitioning; whether the incremental filter still works.
4. Databricks (or Spark in Fabric). Data Factory orchestrates it and moves the data.
</details>

## 7. Practice

`exercises/medium/m03_retry_and_alert.json`, `exercises/hard/h01_parent.json` (with `h01_child.json`).
