# Lesson 4 · Idempotent, incremental loads

**Time:** 1.5 h · **You will be able to:** explain idempotency with an example, load only new data
using saved state, write files atomically, and implement an upsert and an SCD2 update in plain Python.

---

## 1. Why this matters

Orchestrators rerun jobs: automatic retries, backfills, someone clicking "run again". If a rerun
duplicates rows or skips files, your numbers are wrong and nobody notices for weeks. **Idempotent**
is the most important word in data engineering interviews: a job is idempotent when running it twice
gives the same result as running it once.

## 2. The idea

1. Know **what has already been processed** (state: a watermark or a list of files).
2. Write the data in a way that can be repeated (overwrite a partition, or upsert by key).
3. Save the state **after** the data is safely written, and save it atomically.

If the job dies between 2 and 3, the next run redoes some work, and because step 2 is repeatable,
redoing it is harmless.

## 3. Step by step

### 3.1 The problem: a blind append

```python run
target = []

def load_append(batch):
    target.extend(batch)

batch = [{"order_id": 101, "amount": 920}, {"order_id": 102, "amount": 60}]
load_append(batch)
load_append(batch)            # the orchestrator retried after a timeout
print(len(target), "rows; total amount", sum(r["amount"] for r in target))
```

<!-- result -->
```text
4 rows; total amount 1960
```
<!-- /result -->

Two rows became four, and revenue doubled. Nothing failed, so nothing alerted.

### 3.2 Fix 1: upsert by key

Write by key instead of appending. If the key exists, replace it; if not, insert. That's `MERGE` in
SQL and Delta (SQL lesson 8), and a dictionary in Python:

```python run
table = {}

def load_upsert(batch):
    for row in batch:
        table[row["order_id"]] = row

load_upsert(batch)
load_upsert(batch)
print(len(table), "rows; total amount", sum(r["amount"] for r in table.values()))
```

<!-- result -->
```text
2 rows; total amount 980
```
<!-- /result -->

Real upserts also handle **out-of-order data**: only replace a row with a newer version (compare an
`updated_at`), and deduplicate the batch first. That's your `merge_upsert` exercise.

### 3.3 Fix 2: overwrite what you own

For daily partitions, "replace the whole day" is often simpler than row-level upserts: delete and
rewrite `day = 2024-03-07` every time that day is processed. In Delta that's `replaceWhere`; in Spark
with plain Parquet, dynamic partition overwrite. Reruns and backfills just rewrite the same partition.

### 3.4 State: which files are new?

Landing zones receive files all day. Keep a small state file with what you've already loaded, and
compare it with what's there now:

```python run
import json, os, tempfile

workdir = tempfile.mkdtemp()
state_path = os.path.join(workdir, "state.json")

def load_state():
    if not os.path.exists(state_path):
        return {}
    with open(state_path) as f:
        return json.load(f)

def pending(listing):
    seen = load_state()
    # new file, or same name with a newer modification time (it was re-delivered)
    return sorted(name for name, mtime in listing.items() if seen.get(name, -1) < mtime)

def commit(listing):
    seen = load_state()
    seen.update(listing)
    with open(state_path, "w") as f:      # not atomic yet: see 3.5
        json.dump(seen, f)

landing = {"orders_2024-03-06.csv": 100.0, "orders_2024-03-07.csv": 200.0}
print("run 1 loads:", pending(landing))
commit(landing)
print("run 2 loads:", pending(landing))                      # rerun: nothing to do
landing["orders_2024-03-08.csv"] = 300.0
landing["orders_2024-03-07.csv"] = 250.0                     # re-delivered with a fix
print("run 3 loads:", pending(landing))
```

<!-- result -->
```text
run 1 loads: ['orders_2024-03-06.csv', 'orders_2024-03-07.csv']
run 2 loads: []
run 3 loads: ['orders_2024-03-07.csv', 'orders_2024-03-08.csv']
```
<!-- /result -->

Databricks Auto Loader keeps exactly this kind of state in its checkpoint, at any scale, which is
why you use it instead of writing this by hand for cloud storage (module 06). Fabric pipelines use a
watermark table for the same purpose.

### 3.5 Atomic writes

What if the process dies **while** writing `state.json`? You get half a JSON file, and the next run
crashes or, worse, thinks nothing was loaded and reloads everything. The fix: write to a temporary
file in the same folder, then rename it over the real one. `os.replace` is atomic on the same file
system: readers see the old file or the new one, never half of each.

```python run
def atomic_write_json(path, obj):
    folder = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f)
            f.flush()
            os.fsync(f.fileno())           # make sure the bytes reached the disk
        os.replace(tmp, path)              # the atomic step
    except BaseException:
        os.remove(tmp)                     # don't leave junk behind
        raise

atomic_write_json(state_path, {"orders_2024-03-06.csv": 100.0})
print(load_state(), sorted(os.listdir(workdir)))
```

<!-- result -->
```text
{'orders_2024-03-06.csv': 100.0} ['state.json']
```
<!-- /result -->

Delta Lake applies the same principle to whole tables: data files are written first, and a commit is
one atomic write to the transaction log (module 05). Until the commit, readers don't see the new files.

### 3.6 Watermarks for databases and APIs

For a source table or API, state is usually a **high-water mark**: the largest `updated_at` loaded.

```python run
rows = [
    {"id": 1, "updated_at": "2024-03-07T10:00"},
    {"id": 2, "updated_at": "2024-03-07T11:30"},
    {"id": 3, "updated_at": "2024-03-07T09:00"},   # arrived late, with an old timestamp
]
watermark = "2024-03-07T10:30"
lookback = "2024-03-07T08:30"                       # watermark minus a safety window (2 hours here)

print("strict  >", [r["id"] for r in rows if r["updated_at"] > watermark])
print("lookback>", [r["id"] for r in rows if r["updated_at"] > lookback])
new_watermark = max(r["updated_at"] for r in rows)
print("new watermark", new_watermark)
```

<!-- result -->
```text
strict  > [2]
lookback> [1, 2, 3]
new watermark 2024-03-07T11:30
```
<!-- /result -->

The strict filter misses row 3 forever. Reading a lookback window catches late rows; you read some
rows twice, which is fine **because the load is an upsert**. Idempotency is what makes lookbacks safe.
(ISO-8601 strings compare correctly as text; real code compares `datetime` objects.)

### 3.7 SCD type 2 in Python

A type 2 dimension keeps history: when an attribute changes, close the current row and open a new
one. Here is the core step; your `scd2_apply` exercise generalizes it.

```python run
history = [{"id": 1, "city": "Bogota", "valid_from": "2024-01-01", "valid_to": None}]
snapshot = {1: "Medellin"}
as_of = "2024-03-01"

current = next(r for r in history if r["id"] == 1 and r["valid_to"] is None)
if current["city"] != snapshot[1]:
    current["valid_to"] = as_of
    history.append({"id": 1, "city": snapshot[1], "valid_from": as_of, "valid_to": None})

for row in history:
    print(row)
```

<!-- result -->
```text
{'id': 1, 'city': 'Bogota', 'valid_from': '2024-01-01', 'valid_to': '2024-03-01'}
{'id': 1, 'city': 'Medellin', 'valid_from': '2024-03-01', 'valid_to': None}
```
<!-- /result -->

Run the same snapshot again: the current city already matches, so nothing changes. That's the
idempotency test you'll see in the exercise.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| append without dedup | reruns duplicate rows | upsert by key or overwrite the partition |
| saving state **before** writing data | a crash skips data forever | write data, then commit state |
| writing state in place | a crash leaves a corrupt file | temp file + `os.replace` |
| strict `> watermark` only | late rows are skipped forever | lookback window + upsert |
| upsert without comparing versions | an old event overwrites a newer row | update only if `updated_at` is newer |
| duplicate keys in the batch | the result depends on order | dedupe the batch first |

## 5. Recap

- Idempotent = run twice, same result. Design for reruns from day one.
- Upsert by key, or overwrite what you own; never blind-append in a retried job.
- Commit state after the data, atomically.
- Watermark + lookback + upsert handles late data.

## 6. Check yourself

1. A job writes data, then updates the watermark, and crashes between the two. What happens on the
   next run, and is it a problem?
2. Why is `os.replace` safe but `open(path, "w")` + `write` not?
3. Give two ways to make a daily load idempotent.

<details><summary>Answers</summary>

1. The next run reads from the old watermark and processes the same rows again. It's fine if the load
   is an upsert or a partition overwrite; with a blind append it duplicates data.
2. `open(..., "w")` truncates the file immediately, so a crash mid-write leaves it empty or partial.
   `os.replace` swaps a complete temporary file in one atomic step.
3. Overwrite that day's partition (`replaceWhere`), or `MERGE` by key from a deduplicated batch.
</details>

## 7. Practice

`exercises/medium.py`: `latest_per_key`, `sessionize` ·
`exercises/hard.py`: `atomic_write_json`, `merge_upsert`, `scd2_apply` ·
`exercises/pipeline_utils.py`: `IncrementalFileState`.
