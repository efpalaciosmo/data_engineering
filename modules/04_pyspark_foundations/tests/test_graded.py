"""Graded PySpark exercises (easy.py and medium.py).

Each function runs on the course tables (the same data as module 01's retail.sql) and its result
must match the reference solution: same column names, same rows, same order. Numbers are compared
to 2 decimals. The hard exercises (transformations.py) have their own tests.

    uv run pytest modules/04_pyspark_foundations -k easy          # grade one level
    uv run pytest modules/04_pyspark_foundations -k clean_refunds # grade one exercise
    DE_ENGINE=krishiv uv run pytest modules/04_pyspark_foundations   # same tests in ~2 s, no JVM
"""

import importlib.util
import inspect
from datetime import date, datetime
from decimal import Decimal

import pytest

from de_course.exercises import REPO_ROOT, load

pytestmark = pytest.mark.spark
MOD = "04_pyspark_foundations"
LEVELS = ("easy", "medium")


def _reference(level: str):
    path = REPO_ROOT / "solutions" / MOD / f"{level}.py"
    spec = importlib.util.spec_from_file_location(f"_ref_{MOD}_{level}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REFS = {level: _reference(level) for level in LEVELS}
CASES = [
    (level, name)
    for level, ref in REFS.items()
    for name, fn in inspect.getmembers(ref, inspect.isfunction)
    if not name.startswith("_") and fn.__module__ == ref.__name__
]


@pytest.fixture(scope="module")
def tables(spark):
    from de_course.datasets import retail

    return retail(spark)


def _norm(v):
    if isinstance(v, (Decimal, float)):
        return round(float(v), 2)
    if isinstance(v, (date, datetime, str, int, bool)) or v is None:
        return v
    return str(v)


def _rows(df):
    return [tuple(_norm(v) for v in r) for r in df.collect()]


@pytest.mark.parametrize(("level", "name"), CASES, ids=[f"{lv}-{n}" for lv, n in CASES])
def test_matches_reference(tables, level, name):
    expected = getattr(REFS[level], name)(tables)
    exp_rows = _rows(expected)
    assert exp_rows, "reference returned no rows"  # guards against a broken dataset

    got = getattr(load(MOD, f"{level}.py"), name)(tables)
    assert got.columns == expected.columns, f"columns should be {expected.columns}, got {got.columns}"
    got_rows = _rows(got)
    assert len(got_rows) == len(exp_rows), f"expected {len(exp_rows)} rows, got {len(got_rows)}"
    for i, (g, e) in enumerate(zip(got_rows, exp_rows, strict=True)):
        assert g == e, f"row {i + 1} differs: expected {e}, got {g}"
