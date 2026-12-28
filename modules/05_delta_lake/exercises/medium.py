"""Module 05 · Medium: idempotent loads, CDC and table design (lessons 2 and 4). Path-based tables."""

from __future__ import annotations

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: F401


def merge_latest(spark: SparkSession, path: str, updates: DataFrame, key: str, sequence_col: str) -> None:
    """Upsert ``updates`` into the table. The source can hold several rows per ``key``: only
    the one with the highest ``sequence_col`` counts. A target row is updated only when the
    incoming sequence is higher than the stored one, so a late batch cannot undo newer data.
    Source and target have the same columns."""
    raise NotImplementedError


def apply_cdc(spark: SparkSession, path: str, feed: DataFrame) -> None:
    """Target columns: id, name, seq. Feed columns: id, name, op ("I", "U" or "D"), seq.

    Apply the LAST change per id: "D" deletes the row, "I" and "U" insert or update it.
    A change older than or equal to the stored seq must be ignored. The op column is not stored."""
    raise NotImplementedError


def replace_day(df: DataFrame, path: str, day: str) -> None:
    """Table columns: day (string), amount. Replace only the rows of ``day`` with ``df``, so the
    job can be rerun. Other days do not change."""
    raise NotImplementedError


def add_check(spark: SparkSession, path: str, name: str, condition: str) -> None:
    """Add a CHECK constraint, so that writes which break ``condition`` fail from now on."""
    raise NotImplementedError


def create_clustered(spark: SparkSession, path: str, df: DataFrame, columns: list[str]) -> None:
    """Create a new Delta table at ``path`` with liquid clustering on ``columns`` and load ``df``
    into it. (SQL: CREATE TABLE ... USING delta CLUSTER BY (...).)"""
    raise NotImplementedError
