# Lesson 1 · Iterators, generators and the collections you'll use every day

**Time:** 1.5 h · **You will be able to:** process data bigger than memory one record at a time,
build small pipelines out of generators, and pick the right built-in collection for counting,
grouping and windows.

---

## 1. Why this matters

Ingestion scripts read files and APIs that can be larger than the machine's memory. The difference
between `readlines()` and iterating line by line is the difference between a job that works on the
test file and one that works in production. Interviewers test this with "process a 50 GB log file"
questions.

## 2. The idea

A **list** holds all its items in memory. A **generator** produces one item when asked, then pauses.
Memory use stays the same whether the input has 10 rows or 10 billion.

## 3. Step by step

### 3.1 A list vs a generator

```python run
import sys

squares_list = [n * n for n in range(1_000_000)]     # builds all 1,000,000 numbers now
squares_gen = (n * n for n in range(1_000_000))      # builds nothing yet

print(f"list:      about {sys.getsizeof(squares_list) / 1e6:.0f} MB")
print(f"generator: under 1 KB? {sys.getsizeof(squares_gen) < 1_000}")
print("first three:    ", next(squares_gen), next(squares_gen), next(squares_gen))
```

<!-- result -->
```text
list:      about 8 MB
generator: under 1 KB? True
first three:     0 1 4
```
<!-- /result -->

The generator is a tiny object that knows how to compute the next value. `next()` asks for one.
A `for` loop calls `next()` until the generator is exhausted.

### 3.2 Writing a generator with `yield`

A function that contains `yield` returns a generator. Each `yield` hands out one value and pauses
the function right there; the next request resumes it.

```python run
def read_lines(lines):
    for number, line in enumerate(lines, start=1):
        print(f"  (reading line {number})")
        yield line.strip()

source = ["  first ", "second  ", " third"]      # stands in for open("big.log")
gen = read_lines(source)
print("nothing read yet")
print(next(gen))
print(next(gen))
```

<!-- result -->
```text
nothing read yet
  (reading line 1)
first
  (reading line 2)
second
```
<!-- /result -->

Notice the order of the output: a line is read only when someone asks for it. That laziness is what
keeps memory flat. A real file object works the same way: `for line in open(path)` reads one line at a
time, while `f.readlines()` and `f.read()` load everything.

### 3.3 Pipelines of generators

Chain small generators, each doing one job. Nothing runs until the last step pulls data through.

```python run
import json

raw = ['{"id": 1, "amount": 10}', "", '{"id": 2, "amount": 250}', "not json", '{"id": 3, "amount": 99}']

def non_empty(lines):
    for line in lines:
        if line.strip():
            yield line

def parse(lines):
    for line in lines:
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            pass                       # lesson 3 shows how to quarantine instead of dropping

def big_orders(records, threshold):
    for r in records:
        if r["amount"] >= threshold:
            yield r

pipeline = big_orders(parse(non_empty(raw)), threshold=50)
print(list(pipeline))
```

<!-- result -->
```text
[{'id': 2, 'amount': 250}, {'id': 3, 'amount': 99}]
```
<!-- /result -->

This is the same shape as a Spark job (read, filter, parse, filter), just on one machine.

### 3.4 itertools: batching and slicing

Writing records one by one to a database or an API is slow; you usually send **batches**.

```python run
from itertools import batched, islice   # batched: Python 3.12+

ids = range(1, 11)
for batch in batched(ids, 4):
    print("send batch:", batch)

endless = (n for n in range(10**12))     # far too big for a list
print("first five:", list(islice(endless, 5)))
```

<!-- result -->
```text
send batch: (1, 2, 3, 4)
send batch: (5, 6, 7, 8)
send batch: (9, 10)
first five: [0, 1, 2, 3, 4]
```
<!-- /result -->

`islice` takes the first N items of any iterator without materializing it. You'll implement your own
`chunked` (the same as `batched`, returning lists) in the hard exercises.

### 3.5 The `groupby` trap

`itertools.groupby` only groups **consecutive** items with the same key, so the input must be sorted
by that key first:

```python run
from itertools import groupby

events = [("ana", "view"), ("luis", "view"), ("ana", "buy")]

print("unsorted:", [(k, len(list(g))) for k, g in groupby(events, key=lambda e: e[0])])
events.sort(key=lambda e: e[0])
print("sorted:  ", [(k, len(list(g))) for k, g in groupby(events, key=lambda e: e[0])])
```

<!-- result -->
```text
unsorted: [('ana', 1), ('luis', 1), ('ana', 1)]
sorted:   [('ana', 2), ('luis', 1)]
```
<!-- /result -->

For counting or grouping without sorting, use a dictionary (next section).

### 3.6 The collections module

```python run
from collections import Counter, defaultdict, deque

statuses = ["completed", "cancelled", "completed", "returned", "completed"]
print(Counter(statuses))                       # counting
print(Counter(statuses).most_common(1))        # top N

orders = [("CO", 920), ("US", 570), ("CO", 60)]
revenue = defaultdict(float)                   # grouping + summing; no "if key not in dict"
for country, amount in orders:
    revenue[country] += amount
print(dict(revenue))

last_three = deque(maxlen=3)                   # a sliding window: old items fall off
for value in [10, 20, 30, 40]:
    last_three.append(value)
print(list(last_three))
```

<!-- result -->
```text
Counter({'completed': 3, 'cancelled': 1, 'returned': 1})
[('completed', 3)]
{'CO': 980.0, 'US': 570.0}
[20, 30, 40]
```
<!-- /result -->

Dictionaries keep insertion order (guaranteed since Python 3.7), which `dedupe_keep_last` relies on.

### 3.7 How big is "big"? Measure instead of guessing

```python run
import tracemalloc

tracemalloc.start()
total = sum(n for n in range(2_000_000))        # generator: constant memory
gen_peak = tracemalloc.get_traced_memory()[1]
tracemalloc.reset_peak()
total = sum([n for n in range(2_000_000)])      # list: all values at once
list_peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()
print(f"generator peak under 1 MB? {gen_peak < 1e6}")
print(f"list peak over 50 MB?     {list_peak > 50e6}")   # about 70-80 MB, depending on the Python version
```

<!-- result -->
```text
generator peak under 1 MB? True
list peak over 50 MB?     True
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `f.readlines()` / `f.read()` on big files | runs out of memory in production | `for line in f` |
| looping over a generator twice | the second loop sees nothing | rebuild it, or `list()` it if it's small |
| `groupby` on unsorted data | the same key appears in several groups | sort first, or use `defaultdict` |
| `list(...)` "just to debug" left in the pipeline | the laziness is gone | remove it, or `islice` a few items |
| catching every exception in a parser and moving on | bad data disappears silently | quarantine with the reason (lesson 3) |

## 5. Recap

- Generators produce values on demand: constant memory.
- Build pipelines from small generators; the last step pulls the data.
- `batched`/`islice` for batches and samples, `Counter`/`defaultdict`/`deque` for counting, grouping and windows.

## 6. Check yourself

1. What does `gen = (x for x in data); list(gen); list(gen)` return the second time?
2. You need the 10 most common error codes in a 30 GB log. Which tools?
3. Why does `groupby` need sorted input while `defaultdict` doesn't?

<details><summary>Answers</summary>

1. An empty list: a generator can be consumed only once.
2. Iterate the file line by line, extract the code, feed a `Counter`, then `most_common(10)`.
   Memory depends on the number of distinct codes, not the file size.
3. `groupby` looks only at neighbours, so it starts a new group whenever the key changes. A
   `defaultdict` looks the key up in a hash table, so order doesn't matter.
</details>

## 7. Practice

`exercises/easy.py`: `count_by`, `sum_by`, `dedupe_keep_last` ·
`exercises/medium.py`: `read_csv_rows`, `moving_average`, `explode` ·
`exercises/pipeline_utils.py`: `chunked`.
