"""Module 05 exercises: Delta Lake. Work with PATH-based tables (``delta.`/path` `` in SQL)."""

from __future__ import annotations

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: F401


def upsert(spark: SparkSession, target_path: str, updates: DataFrame, key: str) -> None:
    """If no Delta table exists at target_path, create it from ``updates``.
    Otherwise MERGE: update all columns of matching keys, insert new keys."""
    raise NotImplementedError


def scd2_merge(
    spark: SparkSession,
    target_path: str,
    updates: DataFrame,
    key: str,
    tracked_cols: list[str],
    effective_col: str,
) -> None:
    """SCD Type 2.

    ``updates`` has columns: key, *tracked_cols, effective_col (timestamp), one row per key.
    Target columns: key, *tracked_cols, valid_from, valid_to, is_current.

    - table missing        -> create it: every row current, valid_from = effective, valid_to NULL
    - new key              -> insert a current row
    - changed tracked col  -> close the current row (valid_to = effective, is_current = false)
                              AND insert a new current row (valid_from = effective)
    - unchanged            -> do nothing (so rerunning the same batch changes nothing)
    Compare tracked columns NULL-safely. Do it in ONE MERGE (staged-union trick).
    """
    raise NotImplementedError


def read_version(spark: SparkSession, path: str, version: int) -> DataFrame:
    """Return the table as it was at ``version`` (time travel)."""
    raise NotImplementedError


def enable_cdf(spark: SparkSession, path: str) -> None:
    """Turn on the change data feed for the table at ``path``."""
    raise NotImplementedError


def changes_between(spark: SparkSession, path: str, start_version: int, end_version: int) -> DataFrame:
    """Return the change data feed rows (with _change_type, _commit_version) between versions, inclusive."""
    raise NotImplementedError


def append_with_schema_evolution(df: DataFrame, path: str) -> None:
    """Append ``df`` to the table even if ``df`` has extra columns (old rows get NULL there)."""
    raise NotImplementedError


def compact(spark: SparkSession, path: str) -> tuple[int, int]:
    """Run OPTIMIZE (compaction). Return (num_files_before, num_files_after) from DESCRIBE DETAIL."""
    raise NotImplementedError


def operations_history(spark: SparkSession, path: str) -> list[str]:
    """Return the ``operation`` of every commit, oldest first (e.g. ['WRITE', 'MERGE', ...])."""
    raise NotImplementedError


def gold_from_changes(spark: SparkSession, gold_path: str, changes: DataFrame) -> None:
    """Keep a gold total per city up to date from a change data feed (lesson 3).

    Gold columns: city, total (double). ``changes`` has city, amount, _change_type
    (insert, delete, update_preimage, update_postimage). Turn each change into a signed amount,
    sum per city and MERGE: add to existing cities, insert new ones. Do not reread the source table.
    """
    raise NotImplementedError
