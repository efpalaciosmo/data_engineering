# Lesson 1 · DAGs, logical dates, retries and backfills

**Time:** 2.5 h · **You will be able to:** design tasks that can be retried and re-run for any past day without damage.

---

## 1. Why this matters

Orchestrators differ in buttons, not in ideas. These ideas decide whether an incident ends with one
click or with a day of manual repair.

## 2. The idea

A pipeline is a **directed acyclic graph**: tasks are vertices, an edge means "must finish first". A
valid run order is a topological order; a cycle has none. Tasks with no path between them may run in
parallel.

```text
ingest_orders ──┐
                ├──> build_silver ──> quality_check ──> build_gold ──> refresh_report
ingest_products ┘
```

Each run has a **logical date**: the period of data it is responsible for, which is not the moment it
executes. The run for 5 January gives the same result whether it runs on the 6th or in March.

| Term | Meaning |
|---|---|
| retry | run the same task again after a failure |
| repair / rerun failed | run only what did not succeed |
| backfill | run past logical dates that are missing or wrong |
| concurrency limit | how many runs or tasks may be active at once |

## 3. Step by step

### 3.1 A task that cannot be re-run

```python run
import duckdb
db = duckdb.connect()
db.execute("CREATE TABLE raw (sold_on date, amount int)")
db.execute("INSERT INTO raw VALUES ('2027-01-05', 10), ('2027-01-05', 20), ('2027-01-06', 5)")
db.execute("CREATE TABLE daily (sold_on date, total int)")

def bad_task():
    db.execute("INSERT INTO daily SELECT sold_on, sum(amount) FROM raw GROUP BY sold_on")

bad_task()
bad_task()     # someone pressed "rerun"
print(db.execute("SELECT count(*), sum(total) FROM daily").fetchone())
```

<!-- result -->
```text
(4, 70)
```
<!-- /result -->

### 3.2 Parameterised by logical date, replacing its own slice

```python run
db.execute("DELETE FROM daily")

def good_task(logical_date):
    db.execute("BEGIN")
    db.execute("DELETE FROM daily WHERE sold_on = ?", [logical_date])
    db.execute("""INSERT INTO daily
                  SELECT sold_on, sum(amount) FROM raw WHERE sold_on = ? GROUP BY sold_on""", [logical_date])
    db.execute("COMMIT")

for d in ["2027-01-05", "2027-01-06", "2027-01-05"]:
    good_task(d)
print(db.execute("SELECT strftime(sold_on, '%m-%d'), total FROM daily ORDER BY 1").fetchall())
```

<!-- result -->
```text
[('01-05', 30), ('01-06', 5)]
```
<!-- /result -->

Delete and insert in one transaction (in Delta: overwrite with `replaceWhere`, or a `MERGE`). Never
`current_date` inside the task.

### 3.3 Retries that help
Retry **transient** errors (network, throttling, a restarting database), waiting longer each time.

```python run
import random
random.seed(1)
for attempt in range(1, 5):
    ceiling = min(60, 2 ** attempt)
    print(f"attempt {attempt} failed, wait up to {ceiling} s -> {random.uniform(0, ceiling):.1f} s")
```

<!-- result -->
```text
attempt 1 failed, wait up to 2 s -> 0.3 s
attempt 2 failed, wait up to 4 s -> 3.4 s
attempt 3 failed, wait up to 8 s -> 6.1 s
attempt 4 failed, wait up to 16 s -> 4.1 s
```
<!-- /result -->

The randomness ("jitter") stops a hundred tasks from retrying in the same second. A wrong column name
or a failed quality check will not fix itself: fail at once.

### 3.4 Failure propagation
If `build_silver` fails, everything downstream must not run on old data: it is marked
*upstream failed* or *skipped*. Cleanup and alert tasks are the exception; they are declared to run
when something failed.

### 3.5 Backfill safely
1. List the missing dates.
2. Run them oldest first if a day depends on the previous one, otherwise in parallel with a limit.
3. Protect the source and the cluster with a concurrency limit.
4. Do not send the usual notifications or downstream exports for history unless intended.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| `now()` in business logic | pass the logical date as a parameter |
| one giant task | split at points where you would want to restart |
| heavy processing inside the orchestrator | the orchestrator calls Spark or SQL; it does not do the work |
| unlimited retries | a few, with backoff, then alert |
| overlapping runs of the same pipeline | concurrency 1, or make tasks safe under concurrency |

## 5. Recap
- Idempotent + parameterised by logical date = retry and backfill are free.
- Retry only what can succeed next time.
- Failures stop downstream work.

## 6. Check yourself
1. Why is "insert the new rows" not idempotent, and name two writes that are.
2. A nightly run fails at 2 a.m. and you fix it at 10. Which date must it process?
3. When should downstream tasks run although an upstream one failed?

<details><summary>Answers</summary>

1. Running twice adds the rows twice. Replacing the partition; upserting on a key.
2. The same logical date as the failed run, not "today's".
3. Alerting, cleanup, releasing resources.
</details>

## 7. Practice
[`mini_orchestrator.py`](../exercises/mini_orchestrator.py): topological order, retries,
failure propagation, backfill. Write it before reading about Kahn's algorithm, then compare.
