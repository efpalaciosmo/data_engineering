"""Module 09 exercises: data quality rules, quarantine, schema contracts, profiling."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F  # noqa: F401
from pyspark.sql.types import StructType


class SchemaMismatch(AssertionError):
    pass


def check_expectations(df: DataFrame, rules: dict[str, str]) -> dict[str, int]:
    """``rules`` maps a name to a SQL boolean expression that VALID rows satisfy.
    Return {name: number of rows violating it}. A rule evaluating to NULL counts as a violation.
    Compute all counts in ONE pass over the data."""
    raise NotImplementedError


def split_valid_quarantine(df: DataFrame, rules: dict[str, str]) -> tuple[DataFrame, DataFrame]:
    """Return (valid, quarantine). ``valid`` has the original columns, rows passing every rule.
    ``quarantine`` has the original columns plus ``failed_rules`` (array<string>, sorted names)."""
    raise NotImplementedError


def assert_schema(df: DataFrame, expected: StructType) -> None:
    """Raise SchemaMismatch listing every problem, one per line, in this order:
    'missing: <col>' (sorted), 'unexpected: <col>' (sorted), 'type: <col> expected <t1> got <t2>'
    (in expected's column order, using simpleString()). Nullability is ignored."""
    raise NotImplementedError


def profile(df: DataFrame) -> dict[str, dict]:
    """{column: {"nulls": int, "distinct": int, "min": value, "max": value}} in one aggregation."""
    raise NotImplementedError
