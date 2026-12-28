# Module 02 · Python for data engineering

> **Goal:** write the Python that sits around Spark and SQL in real pipelines: streaming through
> data instead of loading it all, retrying flaky APIs correctly, quarantining bad records, and
> making loads safe to rerun. It's also the Python that interviewers test with live coding.

**When:** week 1 of the 8-week plan, after SQL · **Time:** about 10 h (5 lessons + 22 exercises)
**Tools:** standard library and pytest. No Spark yet.

## How to study this module

1. Read each lesson top to bottom. Every example shows the output it really prints; predict it
   before reading it, then run the code yourself in a Python shell or a notebook and change it.
2. Answer "Check yourself" without looking.
3. Do the exercises **without AI**: open the file, read the docstring (it's the spec), replace
   `raise NotImplementedError`, run the tests. Use AI afterwards to review your solution, not to write it.
4. Compare with `solutions/02_python_for_data_engineering/` only after your tests pass or after
   20 minutes stuck.

```bash
uv run pytest modules/02_python_for_data_engineering -q              # everything
uv run pytest modules/02_python_for_data_engineering -k easy -q      # one level
uv run pytest modules/02_python_for_data_engineering -k merge_upsert # one exercise
```

## Lessons

| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [Iterators, generators, collections](lessons/01_iterators_and_collections.md) | 1.5 h | process data bigger than memory; count, group, window |
| 2 | [Errors, retries, decorators](lessons/02_errors_retries_decorators.md) | 1.5 h | retry the right errors with backoff; write decorators |
| 3 | [Messy data](lessons/03_messy_data.md) | 1.5 h | parse JSON/CSV with quarantine, flatten, explode, validate, Decimal |
| 4 | [Idempotent, incremental loads](lessons/04_idempotent_incremental_loads.md) | 1.5 h | state, atomic writes, watermarks, upserts, SCD2 |
| 5 | [Testing and project structure](lessons/05_testing_and_project_structure.md) | 1 h | pure functions, pytest, fixtures, config and secrets |

## Exercises (22, graded by tests)

| Level | File | Functions | Lessons |
|---|---|---|---|
| **Easy** (6) | `exercises/easy.py` | `normalize_email` · `parse_amount` · `parse_date` · `count_by` · `sum_by` · `dedupe_keep_last` | 1, 3 |
| **Medium** (6) | `exercises/medium.py` | `read_csv_rows` · `latest_per_key` · `sessionize` · `moving_average` · `diff_records` · `explode` | 1, 3, 4 |
| **Hard** (10) | `exercises/pipeline_utils.py` | `chunked` · `retry` · `parse_jsonl` · `flatten` · `validate` · `IncrementalFileState` | 1–4 |
| | `exercises/hard.py` | `extract_paginated` · `atomic_write_json` · `merge_upsert` · `scd2_apply` | 2, 4 |

Several medium exercises are the SQL patterns from module 01 written in Python (latest per key,
sessions, moving average, reconciliation). Interviewers like asking for both.

## Extra practice

- Python docs: [`itertools`](https://docs.python.org/3/library/itertools.html),
  [`collections`](https://docs.python.org/3/library/collections.html),
  [`logging` HOWTO](https://docs.python.org/3/howto/logging.html),
  [pytest: how to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html).
- *Fluent Python* (Ramalho): the chapters on iterators, generators and decorators.
- Timed practice: 1 LeetCode easy/medium a day using dictionaries, heaps (`heapq`) and sorting, in
  weeks 1 to 4 of the plan.

## Certification mapping

Python isn't an exam topic on its own, but the Databricks DE Associate and DP-750 assume you can read
and write Python for notebooks, UDFs and job parameters, and DP-700 includes PySpark notebooks in
Fabric. Idempotency, incremental loads and data quality appear in all three.
