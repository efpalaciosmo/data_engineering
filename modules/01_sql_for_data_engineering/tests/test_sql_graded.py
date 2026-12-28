"""Graded SQL exercises (easy, medium and the seed-based hard ones).

Each exercise runs on the course dataset (data/retail.sql), and its result must match the reference
solution exactly: same column names, same rows, same order. Numbers are compared to 2 decimals.

    make test-sql                         # grade your answers
    uv run pytest modules/01_sql_for_data_engineering -k e03      # just one exercise
    DE_TARGET=solutions uv run pytest modules/01_sql_for_data_engineering   # see the reference pass
"""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from de_course.exercises import REPO_ROOT, read_sql

MOD = "01_sql_for_data_engineering"
SEED = (REPO_ROOT / "modules" / MOD / "data" / "retail.sql").read_text()
SOLUTIONS = REPO_ROOT / "solutions" / MOD

# h01-h06 have their own fixtures in test_sql_patterns.py
GRADED = sorted(
    f"{p.parent.name}/{p.name}"
    for p in SOLUTIONS.glob("*/*.sql")
    if not p.name.startswith(("h01", "h02", "h03", "h04", "h05", "h06"))
)


def _norm(v):
    if isinstance(v, (Decimal, float)):
        return round(float(v), 2)
    if isinstance(v, (date, datetime, str, int, bool)) or v is None:
        return v
    return str(v)


def _run(sql: str):
    con = duckdb.connect()
    con.execute(SEED)
    cur = con.execute(sql)
    cols = [d[0].lower() for d in cur.description]
    rows = [tuple(_norm(v) for v in r) for r in cur.fetchall()]
    return cols, rows


@pytest.mark.parametrize("exercise", GRADED, ids=lambda e: Path(e).stem)
def test_matches_reference(exercise):
    exp_cols, exp_rows = _run((SOLUTIONS / exercise).read_text())
    assert exp_rows, "reference solution returned no rows"  # guards against a broken dataset

    got_cols, got_rows = _run(read_sql(MOD, exercise))
    assert got_cols == exp_cols, f"columns should be {exp_cols}, got {got_cols}"
    assert len(got_rows) == len(exp_rows), f"expected {len(exp_rows)} rows, got {len(got_rows)}"
    for i, (got, exp) in enumerate(zip(got_rows, exp_rows, strict=True)):
        assert got == exp, f"row {i + 1} differs: expected {exp}, got {got}"
