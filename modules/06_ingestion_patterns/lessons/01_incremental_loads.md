# Lesson 1 · Incremental loads and idempotency

**Time:** 2 h · **You will be able to:** choose between full, incremental and change-based loads, and make a load that survives being run twice.

---

## 1. Why this matters

Ingestion is where most pipelines break: a retry duplicates rows, a late transaction is skipped
forever, a deleted record survives. "How do you load only new data, and what can go wrong?" is asked
in almost every data engineering interview.

## 2. The idea

| Pattern | Read from the source | Sees updates | Sees deletes | Cost |
|---|---|---|---|---|
| full load | everything | yes | yes | grows with the table |
| append by increasing id | `id > last` | no | no | low |
| watermark | `updated_at > last` | yes | no | low |
| change data capture (CDC) | the database log | yes | yes | low, but needs setup |
| snapshot comparison | everything, then diff | yes | yes | high |

A load is **idempotent** when running it again, with the same input, leaves the target unchanged.
Everything that can fail will be retried, so this is not optional.

```text
watermark load:  read last value ─> extract rows above it ─> write (upsert) ─> save new value
                                                              save LAST: a crash before this repeats safely
```

## 3. Step by step

### 3.1 A source, a target and a naive load

```python run
import duckdb
db = duckdb.connect()
db.execute("CREATE TABLE source (id int PRIMARY KEY, status text, updated_at timestamp)")
db.execute("CREATE TABLE target (id int, status text, updated_at timestamp)")
db.execute("""INSERT INTO source VALUES
  (1, 'paid', '2027-01-05 10:00'), (2, 'open', '2027-01-05 10:05')""")

def show(sql):
    for row in db.execute(sql).fetchall():
        print(*row, sep=" | ")

append = "INSERT INTO target SELECT * FROM source"
db.execute(append)
db.execute(append)        # the retry
show("SELECT id, count(*) AS copies FROM target GROUP BY id ORDER BY id")
```

<!-- result -->
```text
1 | 2
2 | 2
```
<!-- /result -->

The second run doubled the data. An append is only safe if something else guarantees it happens once.

### 3.2 Watermark plus upsert

```python run
db.execute("DROP TABLE target")
db.execute("CREATE TABLE target (id int PRIMARY KEY, status text, updated_at timestamp)")
db.execute("CREATE TABLE state (watermark timestamp)")
db.execute("INSERT INTO state VALUES ('1900-01-01')")

def load(overlap="0 minutes"):
    rows = db.execute(f"""
        SELECT * FROM source
        WHERE updated_at > (SELECT watermark - INTERVAL '{overlap}' FROM state)""").fetchall()
    if rows:
        db.executemany("""INSERT INTO target VALUES (?, ?, ?)
            ON CONFLICT (id) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at""", rows)
        db.execute("UPDATE state SET watermark = greatest(watermark, ?)", [max(r[2] for r in rows)])
    return len(rows)

print("first run:", load())
print("second run:", load())
db.execute("UPDATE source SET status = 'refunded', updated_at = '2027-01-05 10:20' WHERE id = 1")
print("after an update:", load())
show("SELECT * FROM target ORDER BY id")
```

<!-- result -->
```text
first run: 2
second run: 0
after an update: 1
1 | refunded | 2027-01-05 10:20:00
2 | open | 2027-01-05 10:05:00
```
<!-- /result -->

### 3.3 The row that arrives late

`updated_at` is set when a row is written, but it becomes **visible** when its transaction commits. A
long transaction can commit a time *older* than your watermark.

```python run
db.execute("INSERT INTO source VALUES (3, 'open', '2027-01-05 10:15')")   # committed late
print("strict watermark reads:", load())
print("with a 10 minute overlap:", load("10 minutes"))
show("SELECT * FROM target ORDER BY id")
```

<!-- result -->
```text
strict watermark reads: 0
with a 10 minute overlap: 2
1 | refunded | 2027-01-05 10:20:00
2 | open | 2027-01-05 10:05:00
3 | open | 2027-01-05 10:15:00
```
<!-- /result -->

Re-reading an overlap window is safe **because the write is an upsert**: rows seen twice change
nothing. Overlap without upsert would create duplicates.

### 3.4 What a watermark never sees

```python run
db.execute("DELETE FROM source WHERE id = 2")
print("rows read:", load("10 minutes"))
show("SELECT id FROM target EXCEPT SELECT id FROM source")
```

<!-- result -->
```text
rows read: 2
2
```
<!-- /result -->

Row 2 is still in the target. To handle deletes: soft deletes in the source (`deleted_at`), CDC, or a
periodic comparison of keys.

### 3.5 Choosing
| Question | If yes |
|---|---|
| small table (say, under a million rows)? | full load: simplest, self-healing |
| rows never change (events)? | append by id or by ingestion time, with deduplication |
| rows change, a reliable `updated_at` exists, no hard deletes? | watermark + upsert |
| deletes matter, or no update column, or the source cannot take the query load? | CDC |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| saving the watermark before the write | save after; better, derive it from the target |
| `now()` as the watermark | use the maximum value actually read |
| `>=` with plain append | duplicates at the boundary; upsert or deduplicate |
| trusting an application-maintained `updated_at` | check that every writer sets it, bulk scripts included |
| no periodic full reconciliation | compare counts and sums with the source |

## 5. Recap
- Idempotent writes (upsert, or replace a whole partition) make retries boring.
- Watermarks miss deletes and late commits: overlap, soft deletes or CDC.
- The state advances only after the data is safely written.

## 6. Check yourself
1. Your job crashes after writing the target but before saving the watermark. What happens next run?
2. Why does an overlap window require an upsert?
3. A table has no `updated_at`. Name two ways to load it incrementally.

<details><summary>Answers</summary>

1. It reads the same rows again; the upsert leaves the target unchanged. Correct, only repeated work.
2. Because it deliberately reads some rows twice.
3. CDC from the database log; or, for insert-only tables, an increasing key. (Comparing hashes of a
full extract also works, but reads everything.)
</details>

## 7. Practice
- `extract_incremental` in this module's [exercises](../exercises/ingest.py).
- On Azure: [Data Factory project 1](../../../projects/p7_data_factory_azure/01_incremental_warehouse.md).
