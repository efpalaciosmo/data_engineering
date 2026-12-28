# Lesson 1 · AI functions inside a data pipeline

**Time:** 3 h · **You will be able to:** enrich rows with a model, process only what changed, and measure whether the output is good.

---

## 1. Why this matters

Data engineers are now asked to classify tickets, extract fields from text and mask names, as pipeline
steps. A model call is a transformation that is **slow, costs money per row and can be wrong**, and
those three facts decide the design.

## 2. The idea

| Need | Databricks SQL function |
|---|---|
| pick one label | `ai_classify(text, ARRAY('billing', 'shipping', 'other'))` |
| pull out fields | `ai_extract` |
| hide entities | `ai_mask` |
| translate, summarise | `ai_translate`, `ai_summarize` |
| full control of model and prompt | `ai_query(endpoint, prompt, ...)` |

Start with the task function; use `ai_query` when you need your own prompt or output schema. Fabric
has similar AI functions for notebooks on paid capacity. Check which are available in your workspace.

## 3. Step by step

### 3.1 A production shaped query
```sql
INSERT INTO main.silver.ticket_labels
SELECT ticket_id,
       sha2(body, 256)                                          AS input_hash,
       'v3'                                                     AS prompt_version,
       ai_query('<model endpoint>',
                concat('Classify this ticket as billing, shipping or other. Ticket: ', body),
                failOnError => false)                           AS answer,
       current_timestamp()                                      AS labelled_at
FROM main.silver.tickets t
WHERE NOT EXISTS (SELECT 1 FROM main.silver.ticket_labels l
                  WHERE l.ticket_id = t.ticket_id AND l.input_hash = sha2(t.body, 256)
                    AND l.prompt_version = 'v3');
```
`failOnError => false` returns a struct with the response and an error message, so one bad row does
not lose the whole run. Store the model and prompt version: you will change both.

### 3.2 Pay only for what changed

```python run
import duckdb
db = duckdb.connect()
db.execute("CREATE TABLE tickets (id int, body text)")
db.execute("CREATE TABLE labels (id int, input_hash text, prompt_version text)")
db.execute("INSERT INTO tickets VALUES (1, 'charged twice'), (2, 'box arrived broken')")

def pending(version):
    return db.execute("""SELECT id, md5(body), ? FROM tickets t WHERE NOT EXISTS (
        SELECT 1 FROM labels l WHERE l.id = t.id AND l.input_hash = md5(t.body) AND l.prompt_version = ?)""",
        [version, version]).fetchall()

def run(version):
    rows = pending(version)
    if rows:
        db.executemany("INSERT INTO labels VALUES (?, ?, ?)", rows)
    return len(rows)

print("first run:", run("v1"))
print("nothing new:", run("v1"))
db.execute("UPDATE tickets SET body = 'charged three times' WHERE id = 1")
print("one edited:", run("v1"))
print("new prompt:", run("v2"))
```

<!-- result -->
```text
first run: 2
nothing new: 0
one edited: 1
new prompt: 2
```
<!-- /result -->

### 3.3 Measure it
Label a sample by hand once. Run every new prompt or model against it before production.

```python run
truth     = ["billing", "billing", "billing", "shipping", "shipping", "other", "other", "other"]
predicted = ["billing", "billing", "other",   "shipping", "billing",  "other", "other", "other"]

print("accuracy:", sum(t == p for t, p in zip(truth, predicted)) / len(truth))
for label in ["billing", "shipping", "other"]:
    tp = sum(t == p == label for t, p in zip(truth, predicted))
    precision, recall = tp / predicted.count(label), tp / truth.count(label)
    print(f"{label:9s} precision={precision:.2f} recall={recall:.2f}")
```

<!-- result -->
```text
accuracy: 0.75
billing   precision=0.67 recall=0.67
shipping  precision=1.00 recall=0.50
other     precision=0.75 recall=1.00
```
<!-- /result -->

Accuracy hides which class fails. With 8 rows these numbers mean little; use a few hundred, and report
an interval.

### 3.4 Production checklist
- A cap on rows per run, and an alert on spend.
- Validate the output (allowed values, types) like any other data: invalid goes to quarantine.
- Sample outputs weekly; watch the label distribution for drift.
- Check where the model runs and what your organisation allows: the text may contain personal data.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| calling the model for every row every night | only new or changed inputs |
| trusting free text output | ask for a schema, validate it |
| no evaluation set | hand label before shipping |
| using a model where a `CASE` or regex works | cheaper, exact, testable |

## 5. Recap
- Incremental, versioned, validated, evaluated.

## 6. Check yourself
1. Why store a hash of the input?
2. 99% of tickets are "other". What is the accuracy of always answering "other", and what should you look at?

<details><summary>Answers</summary>

1. To recompute only when the content changes.
2. 0.99; precision and recall of the rare classes.
</details>

## 7. Practice
Classify 50 invented tickets on Free Edition (if AI functions are enabled), store version and hash,
and score against your own labels.
