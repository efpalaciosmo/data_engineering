"""Reference solutions for module 09."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import StructType


class SchemaMismatch(AssertionError):
    pass


def _passes(expr: str):
    # NULL result -> treated as failure
    return F.coalesce(F.expr(expr), F.lit(False))


def check_expectations(df: DataFrame, rules: dict[str, str]) -> dict[str, int]:
    row = df.agg(*[F.sum((~_passes(e)).cast("int")).alias(n) for n, e in rules.items()]).first()
    return {n: int(row[n] or 0) for n in rules}


def split_valid_quarantine(df: DataFrame, rules: dict[str, str]):
    failed = F.array_sort(
        F.filter(F.array(*[F.when(~_passes(e), F.lit(n)) for n, e in rules.items()]), lambda x: x.isNotNull())
    )
    tagged = df.withColumn("failed_rules", failed)
    valid = tagged.where(F.size("failed_rules") == 0).drop("failed_rules")
    quarantine = tagged.where(F.size("failed_rules") > 0)
    return valid, quarantine


def assert_schema(df: DataFrame, expected: StructType) -> None:
    actual = {f.name: f.dataType for f in df.schema}
    exp = {f.name: f.dataType for f in expected}
    problems = [f"missing: {c}" for c in sorted(set(exp) - set(actual))]
    problems += [f"unexpected: {c}" for c in sorted(set(actual) - set(exp))]
    problems += [
        f"type: {f.name} expected {f.dataType.simpleString()} got {actual[f.name].simpleString()}"
        for f in expected
        if f.name in actual and actual[f.name] != f.dataType
    ]
    if problems:
        raise SchemaMismatch("\n".join(problems))


def profile(df: DataFrame) -> dict[str, dict]:
    aggs = []
    for c in df.columns:
        aggs += [
            F.sum(F.col(c).isNull().cast("int")).alias(f"{c}__nulls"),
            F.countDistinct(c).alias(f"{c}__distinct"),
            F.min(c).alias(f"{c}__min"),
            F.max(c).alias(f"{c}__max"),
        ]
    row = df.agg(*aggs).first()
    return {c: {k: row[f"{c}__{k}"] for k in ("nulls", "distinct", "min", "max")} for c in df.columns}
