"""Module 05 · Easy: everyday table operations (lessons 1 and 2). Path-based tables."""

from __future__ import annotations

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: F401


def write_table(df: DataFrame, path: str) -> None:
    """Write ``df`` as a Delta table at ``path``, replacing whatever data is there."""
    raise NotImplementedError


def latest_version(spark: SparkSession, path: str) -> int:
    """Return the number of the newest commit of the table (the first write is version 0)."""
    raise NotImplementedError


def restore_version(spark: SparkSession, path: str, version: int) -> None:
    """Bring the table back to how it was at ``version``, as a NEW commit (history is kept)."""
    raise NotImplementedError


def delete_rows(spark: SparkSession, path: str, condition: str) -> int:
    """Delete the rows matching the SQL ``condition`` and return how many rows were deleted.

    Count before and after, or read the operation metrics of the last commit."""
    raise NotImplementedError


def raise_prices(spark: SparkSession, path: str, category: str, percent: float) -> None:
    """Table columns: product_id, category, price (double). Raise the price of one category
    by ``percent`` (10 means +10%), rounded to 2 decimals. Other rows do not change."""
    raise NotImplementedError
