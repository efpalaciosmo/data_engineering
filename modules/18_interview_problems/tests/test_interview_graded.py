"""Interview questions, in SQL (DuckDB) and in PySpark. The SQL reference solution grades both.

    uv run pytest modules/18_interview_problems -k h01                  # one SQL exercise
    uv run pytest modules/18_interview_problems -k spark_login_streaks  # the same question in PySpark
"""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from de_course.exercises import REPO_ROOT, load, read_sql

MOD = "18_interview_problems"
SEED = (REPO_ROOT / "modules" / MOD / "data" / "interview.sql").read_text()
SOLUTIONS = REPO_ROOT / "solutions" / MOD
GRADED = sorted(f"{p.parent.name}/{p.name}" for p in SOLUTIONS.glob("*/*.sql"))
SPARK_TYPES = {"INTEGER": "int", "VARCHAR": "string", "DATE": "date", "TIMESTAMP": "timestamp", "BOOLEAN": "boolean"}


def _norm(v):
    if isinstance(v, (Decimal, float)):
        return round(float(v), 2)
    if isinstance(v, (date, datetime, str, int, bool)) or v is None:
        return v
    return str(v)


def _database():
    con = duckdb.connect()
    con.execute(SEED)
    return con


def _run(sql: str):
    cur = _database().execute(sql)
    return [d[0].lower() for d in cur.description], [tuple(_norm(v) for v in r) for r in cur.fetchall()]


def _check(got_cols, got_rows, exercise):
    exp_cols, exp_rows = _run((SOLUTIONS / exercise).read_text())
    assert exp_rows, "reference solution returned no rows"
    assert got_cols == exp_cols, f"columns should be {exp_cols}, got {got_cols}"
    assert len(got_rows) == len(exp_rows), f"expected {len(exp_rows)} rows, got {len(got_rows)}"
    for i, (got, exp) in enumerate(zip(got_rows, exp_rows, strict=True)):
        assert got == exp, f"row {i + 1} differs: expected {exp}, got {got}"


@pytest.mark.parametrize("exercise", GRADED, ids=lambda e: Path(e).stem)
def test_sql(exercise):
    _check(*_run(read_sql(MOD, exercise)), exercise)


@pytest.fixture(scope="module")
def tables(spark):
    con = _database()
    out = {}
    for (name,) in con.execute("SELECT table_name FROM information_schema.tables").fetchall():
        schema = ", ".join(f"{c} {SPARK_TYPES[t]}" for c, t, *_ in con.execute(f"DESCRIBE {name}").fetchall())
        out[name] = spark.createDataFrame(con.execute(f"SELECT * FROM {name}").fetchall(), schema)
    return out


@pytest.mark.spark
@pytest.mark.parametrize("exercise", GRADED, ids=lambda e: "spark_" + Path(e).stem[4:])
def test_pyspark(exercise, tables):
    df = getattr(load(MOD, "pyspark_questions.py"), "spark_" + Path(exercise).stem[4:])(tables)
    _check([c.lower() for c in df.columns], [tuple(_norm(v) for v in r) for r in df.collect()], exercise)
