"""Module 07 exercises: Structured Streaming."""

from __future__ import annotations

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import (
    DataFrame,
    SparkSession,
    Window,  # noqa: F401
)
from pyspark.sql import functions as F  # noqa: F401


def windowed_counts(events: DataFrame, window: str, watermark: str) -> DataFrame:
    """Count events per (tumbling event-time window, ``key``).

    ``events`` has columns ``event_time`` (timestamp) and ``key`` (string).
    Apply ``withWatermark("event_time", watermark)`` first. Output columns:
    ``window_start``, ``window_end``, ``key``, ``n``. Works for batch and streaming DataFrames.
    """
    raise NotImplementedError


def run_upsert_stream(
    spark: SparkSession, source_path: str, target_path: str, checkpoint: str, key: str, ts_col: str
) -> None:
    """Stream the Delta table at ``source_path`` into the existing Delta table at ``target_path``.

    Use ``foreachBatch``: inside each micro-batch keep the latest row per key (by ``ts_col``) and
    MERGE it into the target, only updating when the incoming ``ts_col`` is newer.
    Use ``trigger(availableNow=True)`` and wait for completion.
    """
    raise NotImplementedError
