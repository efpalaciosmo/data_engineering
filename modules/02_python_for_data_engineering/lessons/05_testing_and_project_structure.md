# Lesson 5 · Testing and structuring pipeline code

**Time:** 1 h · **You will be able to:** split pipeline code so it can be tested, write pytest tests
with fixtures and parametrization, and set up configuration and logging the way production
projects do.

---

## 1. Why this matters

Data bugs are expensive because they are silent: the job succeeds and the numbers are wrong.
Unit tests on transformation logic are the cheapest protection, and "how do you test a pipeline?" is
a standard interview question. Every exercise in this course is graded by pytest, so you'll also
read and write tests all the time.

## 2. The idea

Separate **I/O** (reading files, calling APIs, writing tables) from **logic** (pure functions:
input in, output out, nothing else touched). Test the logic with small in-memory examples; test the
I/O with a few integration tests.

## 3. Step by step

### 3.1 Pure functions are easy to test

```python run
from decimal import Decimal

def order_revenue(items):
    """Pure: depends only on its input, changes nothing outside."""
    return sum(Decimal(str(i["qty"])) * Decimal(str(i["price"])) * (1 - Decimal(str(i["discount"])))
               for i in items)

items = [{"qty": 2, "price": 150, "discount": 0.10}, {"qty": 1, "price": 10, "discount": 0}]
assert order_revenue(items) == Decimal("280.00")
assert order_revenue([]) == 0
print("checks passed:", order_revenue(items))
```

<!-- result -->
```text
checks passed: 280.0
```
<!-- /result -->

Compare with a function that reads a file, calls an API, computes revenue and writes to a database
in one go: you can't test the arithmetic without a file, an API and a database.

### 3.2 A pytest test file

pytest finds files named `test_*.py` and functions named `test_*`, and uses plain `assert`:

```python
# tests/test_revenue.py
from decimal import Decimal

import pytest

from my_pipeline.transform import order_revenue


def test_revenue_applies_discount():
    items = [{"qty": 2, "price": 150, "discount": 0.10}]
    assert order_revenue(items) == Decimal("270.00")


@pytest.mark.parametrize(
    "items, expected",
    [
        ([], Decimal("0")),                                              # empty order
        ([{"qty": 1, "price": 10, "discount": 0}], Decimal("10")),        # no discount
        ([{"qty": 3, "price": 20, "discount": 1}], Decimal("0")),         # 100% discount
    ],
)
def test_revenue_edge_cases(items, expected):
    assert order_revenue(items) == expected


def test_negative_quantity_is_rejected():
    with pytest.raises(ValueError):
        order_revenue([{"qty": -1, "price": 10, "discount": 0}])
```

`parametrize` runs the same test with several inputs; each shows up as its own pass or fail.
`pytest.raises` checks that bad input fails the way you intended. (That last test fails with the
function above, which is the point of writing it: decide how negative quantities should behave.)

### 3.3 Fixtures: reusable setup

A fixture is a function that prepares something a test needs; pytest passes it in by name.
Built-in fixtures you'll use constantly:

| Fixture | Gives you |
|---|---|
| `tmp_path` | a fresh temporary folder (a `pathlib.Path`) for each test |
| `monkeypatch` | replace an attribute, env variable or function for one test |
| `caplog` | captured log records, to assert on warnings |
| `capsys` | captured stdout/stderr |

This course defines its own `spark` fixture in `conftest.py` (one SparkSession shared by all tests),
which is how PySpark projects test transformations (module 09).

```python
def test_state_survives_rerun(tmp_path):
    state = IncrementalFileState(str(tmp_path / "state.json"))
    files = {"a.csv": 1.0}
    assert state.pending(files) == ["a.csv"]
    state.commit(files)
    assert state.pending(files) == []


def test_reads_config_from_env(monkeypatch):
    monkeypatch.setenv("SOURCE_URL", "https://example.test/api")
    assert load_config().source_url == "https://example.test/api"
```

### 3.4 What to test in a pipeline

| Test | Example | Where |
|---|---|---|
| unit | revenue math, parsing, dedup rules, SCD2 logic | pytest, local, seconds |
| data contract | required columns and types of the output | pytest + small DataFrames |
| integration | the job reads a sample file and writes the expected table | CI, Databricks Free Edition |
| data quality in production | no NULL keys, row counts within range | Lakeflow expectations, checks after each run (module 09) |

Test the cases that break pipelines: empty input, NULLs, duplicates, ties, late data, a rerun.

### 3.5 Project layout

```text
my_pipeline/
  pyproject.toml            # dependencies, tool settings (ruff, pytest)
  src/my_pipeline/
    config.py               # reads settings from environment variables
    extract.py              # I/O: APIs, files
    transform.py            # pure logic: easy to test
    load.py                 # I/O: writes
    main.py                 # wires them together; the job's entry point
  tests/
    conftest.py             # shared fixtures
    test_transform.py
```

The `src/` layout forces you to install the package (`uv sync` installs it in editable mode), so tests import the same
code that production runs. This repository uses the same layout (`src/de_course`).

### 3.6 Configuration and secrets

```python run
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    source_url: str
    batch_size: int = 500

def load_config(env=os.environ):
    return Config(
        source_url=env["SOURCE_URL"],                        # required: fail fast if missing
        batch_size=int(env.get("BATCH_SIZE", "500")),        # optional, with a default
    )

print(load_config({"SOURCE_URL": "https://example.test/api", "BATCH_SIZE": "1000"}))
try:
    load_config({})
except KeyError as e:
    print("missing setting:", e)
```

<!-- result -->
```text
Config(source_url='https://example.test/api', batch_size=1000)
missing setting: 'SOURCE_URL'
```
<!-- /result -->

Never put passwords or keys in code or in Git. Locally use environment variables (a `.env` file
that's in `.gitignore`); on Azure use Key Vault; on Databricks use secret scopes
(`dbutils.secrets.get`), covered in module 14.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| logic mixed with I/O | can't test without real systems | pure functions for logic |
| tests only for the happy path | NULLs and duplicates break production | parametrize edge cases |
| tests that call real APIs | slow, flaky, may cost money | fake the dependency (inject it, `monkeypatch`) |
| one test checks ten things | a failure doesn't tell you what broke | one behaviour per test, clear names |
| secrets in notebooks | leaked keys in Git history | env vars, Key Vault, secret scopes |

## 5. Recap

- Pure functions for logic, thin I/O around them.
- pytest: `assert`, `parametrize`, `raises`, fixtures (`tmp_path`, `monkeypatch`).
- Test edge cases and reruns, not just the happy path.
- `src/` layout, config from the environment, secrets outside the code.

## 6. Check yourself

1. What makes a function "pure", and why does it matter for tests?
2. How would you test code that sleeps between retries without waiting?
3. Which edge cases would you test for a deduplication function?

<details><summary>Answers</summary>

1. Its output depends only on its input and it changes nothing outside (no files, no globals, no
   network). You test it with a few literal values, fast and repeatably.
2. Pass the `sleep` function in as a parameter and give it a fake that records the waits (like the
   `retry` tests in this module), or `monkeypatch` `time.sleep`.
3. Empty input, one row, several rows for one key, ties on the ordering column, NULL keys, input in
   a different order (the result must not change), and running it twice.
</details>

## 7. Practice

Read `tests/test_levels.py` and `tests/test_pipeline_utils.py` in this module: each test is an
example of the patterns above. Then add one test of your own for an edge case they don't cover,
for example `parse_amount("-5")` or `sessionize` with two events at the same time.
