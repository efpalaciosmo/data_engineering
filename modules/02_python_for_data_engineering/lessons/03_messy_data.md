# Lesson 3 · Messy data: parsing, quarantine, nested JSON and validation

**Time:** 1.5 h · **You will be able to:** parse JSON lines and CSV without losing bad records,
flatten and explode nested JSON, validate records against a schema, and handle money correctly.

---

## 1. Why this matters

APIs send nested JSON with missing fields; partners send CSVs with stray spaces and "N/A". Bronze
ingestion code has three jobs: keep every good record, keep every bad record **somewhere with a
reason**, and never crash on one bad line. Spark does much of this for you (`PERMISSIVE` mode,
`_rescued_data` in Auto Loader), and this lesson is the logic underneath.

## 2. The idea

`raw → parse → validate → (good records, quarantined records with reasons)`

## 3. Step by step

### 3.1 JSON lines with a quarantine

JSON Lines (`.jsonl`) is one JSON object per line, the most common format for API dumps and event
logs. Parse each line on its own so one bad line doesn't kill the file:

```python run
import json

raw_lines = [
    '{"order_id": 101, "customer": {"id": 1, "country": "CO"}, "items": [{"sku": "LAP", "qty": 1}]}',
    '{"order_id": 102, "customer": {"id": 1, "country": "CO"}, "items": []}',
    '{"order_id": 103, "customer": {"id": 2}',                 # truncated: invalid JSON
    '',
    '[1, 2, 3]',                                               # valid JSON, but not an object
]

good, quarantine = [], []
for line_no, line in enumerate(raw_lines, start=1):
    if not line.strip():
        continue
    try:
        value = json.loads(line)
    except json.JSONDecodeError as e:
        quarantine.append({"line": line_no, "error": f"invalid json: {e.msg}", "raw": line})
        continue
    if not isinstance(value, dict):
        quarantine.append({"line": line_no, "error": "not an object", "raw": line})
        continue
    good.append(value)

print(len(good), "good")
for q in quarantine:
    print(q["line"], q["error"])
```

<!-- result -->
```text
2 good
3 invalid json: Expecting ',' delimiter
5 not an object
```
<!-- /result -->

The quarantine record keeps **line number, reason and raw text**: enough to fix the source and replay.
Count both; an alert when the bad ratio jumps (say from 0.1% to 20%) catches a broken upstream
deploy early.

### 3.2 Flatten nested objects

Tables want columns. Flattening turns nested keys into dotted names, which is what Spark's
`col("customer.country")` reads and what `select("customer.*")` expands.

```python run
def flatten(record, prefix=""):
    out = {}
    for key, value in record.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(flatten(value, name))         # recurse into nested objects
        else:
            out[name] = value
    return out

print(flatten(good[0]))
```

<!-- result -->
```text
{'order_id': 101, 'customer.id': 1, 'customer.country': 'CO', 'items': [{'sku': 'LAP', 'qty': 1}]}
```
<!-- /result -->

### 3.3 Explode lists into rows

A list inside a record (order items) becomes one row per element. In Spark that's `explode()`; with
`explode_outer()` an empty list keeps one row with NULLs instead of dropping the order.

```python run
def explode_items(order):
    base = {k: v for k, v in flatten(order).items() if k != "items"}
    return [{**base, **{f"item.{k}": v for k, v in item.items()}} for item in order["items"]]

for order in good:
    print(order["order_id"], explode_items(order))
```

<!-- result -->
```text
101 [{'order_id': 101, 'customer.id': 1, 'customer.country': 'CO', 'item.sku': 'LAP', 'item.qty': 1}]
102 []
```
<!-- /result -->

Order 102 disappears because it has no items: that's `explode` behaviour. Decide on purpose whether
the business wants it (use `explode_outer` in Spark if not).

### 3.4 Validate with a schema

Check presence and types before loading. A list of readable problems is more useful than a boolean:

```python run
def validate(record, schema, required):
    problems = [f"missing: {f}" for f in sorted(required) if record.get(f) is None]
    for field, expected in schema.items():
        value = record.get(field)
        if value is not None and not isinstance(value, expected):
            problems.append(f"type: {field} should be {expected.__name__}, got {type(value).__name__}")
    return problems

schema = {"order_id": int, "customer.id": int, "customer.country": str}
required = {"order_id", "customer.id", "customer.country"}

for rec in [{"order_id": 101, "customer.id": 1, "customer.country": "CO"},
            {"order_id": "104", "customer.id": 3},
            {"order_id": True, "customer.id": 4, "customer.country": "US"}]:
    print(rec.get("order_id"), validate(rec, schema, required) or "ok")
```

<!-- result -->
```text
101 ok
104 ['missing: customer.country', 'type: order_id should be int, got str']
True ok
```
<!-- /result -->

Look at the last record: `True` passed as an `int`, because in Python `bool` is a subclass of `int`.
Your `pipeline_utils.validate` must reject it. For bigger projects, libraries like `pydantic` do this
with classes; in Spark you declare a schema (`StructType`) and let the reader enforce it (module 04).

### 3.5 Dataclasses: give records a shape

```python run
from dataclasses import dataclass, asdict
from datetime import date

@dataclass(frozen=True)          # frozen: immutable, safe to use as a dict key or in a set
class Refund:
    refund_id: int
    order_id: int
    amount: float
    refunded_on: date

r = Refund(1, 107, 80.0, date(2024, 3, 10))
print(r)
print(asdict(r))
```

<!-- result -->
```text
Refund(refund_id=1, order_id=107, amount=80.0, refunded_on=datetime.date(2024, 3, 10))
{'refund_id': 1, 'order_id': 107, 'amount': 80.0, 'refunded_on': datetime.date(2024, 3, 10)}
```
<!-- /result -->

Type hints on a dataclass document the shape and let your editor and `mypy` catch mistakes; they
are **not checked at runtime**: `Refund("x", None, "a lot", "today")` would be accepted. Validate at
the boundary (when data comes in), then trust the types inside.

### 3.6 Money: Decimal, not float

```python run
from decimal import Decimal

print(0.1 + 0.2)                                   # binary floating point can't store 0.1 exactly
print(Decimal("0.1") + Decimal("0.2"))
print(0.1 + 0.2 == 0.3, Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))
print(Decimal("1,000".replace(",", "")).quantize(Decimal("0.01")))
```

<!-- result -->
```text
0.30000000000000004
0.3
False True
1000.00
```
<!-- /result -->

Use `Decimal` (and `DECIMAL(p, s)` columns in SQL and Spark) for money. Create it from a **string**:
`Decimal(0.1)` copies the float's error.

### 3.7 CSV: use the csv module, never split(",")

```python run
import csv, io

text = 'id,name,city\n1,"Gomez, Ana",Bogota\n2, Luis ,\n'
print([line.split(",") for line in text.splitlines()][1])      # wrong: the quoted comma splits
for row in csv.DictReader(io.StringIO(text)):
    print({k: (v.strip() or None) for k, v in row.items()})
```

<!-- result -->
```text
['1', '"Gomez', ' Ana"', 'Bogota']
{'id': '1', 'name': 'Gomez, Ana', 'city': 'Bogota'}
{'id': '2', 'name': 'Luis', 'city': None}
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `try: ... except: pass` while parsing | bad records vanish | quarantine with line, reason and raw text |
| `json.load(f)` on a 20 GB file | loads everything into memory | JSON Lines, parse line by line |
| `isinstance(x, int)` to check integers | `True` passes | also check `not isinstance(x, bool)` |
| `float` for money | `0.1 + 0.2 != 0.3`, cents drift | `Decimal("...")` / `DECIMAL(p, s)` |
| `line.split(",")` for CSV | breaks on quoted commas | `csv` module (or Spark's CSV reader) |
| `explode` when empty lists matter | parents silently dropped | `explode_outer` / handle empty lists |

## 5. Recap

- Parse per record; good records continue, bad ones go to quarantine with a reason.
- Flatten objects into dotted columns; explode lists into rows (and know what happens to empty lists).
- Validate at the boundary; `bool` is an `int` in Python.
- Money in `Decimal`; CSV with the `csv` module.

## 6. Check yourself

1. What three things should a quarantine record contain?
2. `explode` vs `explode_outer` on an order with an empty `items` list?
3. Why is `Decimal(0.1)` different from `Decimal("0.1")`?

<details><summary>Answers</summary>

1. Where it came from (file and line or offset), why it failed, and the raw content. A load time or
   batch id helps too.
2. `explode` returns no rows for that order; `explode_outer` returns one row with NULL item columns.
3. `0.1` is already a binary float with a tiny error before `Decimal` sees it; the string is exact.
</details>

## 7. Practice

`exercises/easy.py`: `normalize_email`, `parse_amount`, `parse_date` ·
`exercises/medium.py`: `explode`, `read_csv_rows`, `diff_records` ·
`exercises/pipeline_utils.py`: `parse_jsonl`, `flatten`, `validate`.
