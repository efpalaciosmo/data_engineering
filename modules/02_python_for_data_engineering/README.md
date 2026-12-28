# Module 02 · Python for data engineering

> **Goal:** write Python that survives production: streaming over data instead of loading it all,
> retrying flaky APIs correctly, quarantining bad records, validating schemas and making
> incremental loads idempotent. This is the Python that sits *around* Spark (ingestion scripts,
> API extractors, orchestration glue, tests) and the Python interviewers probe with live coding.

**Time:** ~8 h · **Tools:** standard library + pytest.

## 1. Theory

### 1.1 Iterators and generators: constant memory
A generator yields one item at a time, so memory is O(1) in the size of the input, not O(n).
`for line in open(path)` already streams; `f.readlines()` does not. Chain generators to build
pipelines (`read → parse → validate → batch → write`) that can process files bigger than RAM.
`itertools.islice`, `itertools.batched` (3.12+), `itertools.groupby` (input must be sorted by the key!)
are interview favourites.

### 1.2 Failure is normal: retries with exponential backoff
Networks and APIs fail transiently (HTTP 429/503, timeouts). Retry *only* transient errors, wait
$d_k = d_0 \cdot 2^{k-1}$ between attempts (plus random jitter in real systems so many clients don't
retry in lockstep), cap the number of attempts, then fail loudly. Never retry a non-idempotent
operation (e.g. "charge card") without an idempotency key.

### 1.3 Idempotency: the most important word in data engineering
A job is **idempotent** if running it twice produces the same result as running it once. Orchestrators
*will* rerun your jobs (retries, backfills, manual reruns). Techniques:
- keep **state** (a watermark or the set of processed files) and **commit it after** the data is written;
- write atomically (write to a temp file, then `os.replace`, which is atomic on the same filesystem);
- use `MERGE`/upserts or partition overwrite instead of blind appends.
This is exactly what Auto Loader checkpoints and Fabric pipeline watermarks do for you (modules 06, 11).

### 1.4 Bad data: quarantine, don't crash, don't silently drop
Parse what you can, send the rest to a **dead-letter / quarantine** location with enough context
(line number, raw payload, error) to fix and replay it. Count both; alert when the bad ratio spikes.

### 1.5 Typing, dataclasses and structure
Use type hints, `dataclasses` (or `pydantic` for validation-heavy code), small pure functions and
`logging` instead of `print`. Pure functions are trivially unit-testable, which is the whole game in module 09.

### 1.6 Project layout you will reuse
```
my_pipeline/
  pyproject.toml
  src/my_pipeline/{extract.py, transform.py, load.py, config.py}
  tests/{test_transform.py, conftest.py}
```
Configuration through environment variables or a config file, never hard-coded secrets
(Key Vault / Databricks secrets in the cloud, module 14).

## 2. Exercises
Implement every function in `exercises/pipeline_utils.py` (docstrings are the spec).

```bash
pytest modules/02_python_for_data_engineering -q
```

1. `chunked` – batch an iterable lazily.
2. `retry` – decorator with exponential backoff (the `sleep` argument makes it testable).
3. `parse_jsonl` – parse JSON lines, quarantine bad ones with line numbers.
4. `flatten` – flatten nested JSON into dotted columns (what Spark's `col("a.b")` does for you).
5. `validate` – lightweight schema validation.
6. `IncrementalFileState` – idempotent "which files are new?" with atomic state commits.

**Stretch:** write `extract_paginated(fetch_page)` that walks a cursor-paginated REST API, uses
`retry`, and yields records; test it with a fake `fetch_page`.

## 3. Resources
- *Fluent Python* (Ramalho), chapters on iterators/generators and decorators.
- [Real Python: Python generators](https://realpython.com/introduction-to-python-generators/)
- Python docs: [`itertools`](https://docs.python.org/3/library/itertools.html), [`pathlib`](https://docs.python.org/3/library/pathlib.html), [`logging` HOWTO](https://docs.python.org/3/howto/logging.html)

## 4. Self-check
1. Define idempotency and give two ways to make an append-only load idempotent.
2. Why add jitter to backoff?
3. What happens with `itertools.groupby` on unsorted input?
4. Where do you store the watermark, and when exactly do you update it?
