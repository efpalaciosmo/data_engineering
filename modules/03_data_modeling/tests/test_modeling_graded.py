"""Graded modeling exercises on the course dataset. Your result must match the reference solution:
same column names, same rows, same order. Numbers are compared to 2 decimals.

    uv run pytest modules/03_data_modeling            # everything, including the star schema
    uv run pytest modules/03_data_modeling -k e03     # just one exercise
"""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from de_course.exercises import REPO_ROOT, read_sql

MOD = "03_data_modeling"
SEED = (REPO_ROOT / "modules/01_sql_for_data_engineering/data/retail.sql").read_text()
SOLUTIONS = REPO_ROOT / "solutions" / MOD

GRADED = sorted(f"{p.parent.name}/{p.name}" for p in SOLUTIONS.glob("*/*.sql"))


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
