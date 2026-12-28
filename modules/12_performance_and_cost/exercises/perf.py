"""Module 12 exercises: performance diagnosis and fixes."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F  # noqa: F401


def join_strategy(df: DataFrame) -> str:
    """Return 'broadcast_hash', 'sort_merge', 'shuffle_hash' or 'other' by inspecting the physical
    plan text (hint: df._jdf.queryExecution().executedPlan().toString(), or explain to a string)."""
    raise NotImplementedError


def skew_report(df: DataFrame, key: str, top: int = 3) -> dict:
    """{"top": [(key_value, rows), ...] largest first (ties by key), "ratio": max_rows / median_rows}.
    Use a single groupBy; median = percentile_approx(rows, 0.5) is fine."""
    raise NotImplementedError


def salted_join(big: DataFrame, small: DataFrame, key: str, salt_buckets: int) -> DataFrame:
    """Inner join on ``key`` that spreads hot keys: add a random salt in [0, salt_buckets) to ``big``,
    replicate ``small`` once per salt value, join on (key, salt), drop the salt.
    Result must equal big.join(small, key)."""
    raise NotImplementedError


def write_with_target_files(df: DataFrame, path: str, n_files: int) -> None:
    """Write Parquet to ``path`` (overwrite) producing exactly n_files data files."""
    raise NotImplementedError
