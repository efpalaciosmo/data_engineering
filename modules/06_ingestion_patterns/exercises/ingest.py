"""Module 06 exercises: ingestion patterns."""

from __future__ import annotations

import sqlite3
from typing import Any

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import (
    DataFrame,
    SparkSession,
    Window,  # noqa: F401
)
from pyspark.sql import functions as F  # noqa: F401
from pyspark.sql.types import StructType


def ingest_new_files(
    spark: SparkSession, source_dir: str, target_path: str, checkpoint_dir: str, schema: StructType
) -> int:
    """Incrementally ingest JSON-lines files from ``source_dir`` into a Delta table.

    - read with Structured Streaming (file source + ``schema``), so the checkpoint remembers files
    - add ``_ingested_at`` (current timestamp) and ``_source_file`` (the file path; hint:
      the ``_metadata.file_path`` column)
    - write to Delta at ``target_path`` with ``trigger(availableNow=True)`` and wait for completion
    - return the number of rows in the target afterwards
    Running it twice with no new files must not add rows.
    """
    raise NotImplementedError


def extract_incremental(
    conn: sqlite3.Connection, table: str, watermark_col: str, last_watermark: Any | None
) -> tuple[list[dict], Any | None]:
    """High-watermark extraction.

    Return (rows, new_watermark). ``rows`` are dicts of rows with watermark_col > last_watermark
    (all rows if last_watermark is None), ordered by watermark_col. ``new_watermark`` is the max
    seen, or ``last_watermark`` unchanged when nothing is new. Use a parameterised query.
    """
    raise NotImplementedError


def apply_cdc(spark: SparkSession, target_path: str, changes: DataFrame, key: str, seq_col: str) -> None:
    """Apply a batch of CDC records to the Delta table at ``target_path`` (it already exists).

    ``changes`` columns: op ('I'|'U'|'D'), key, data columns..., seq_col.
    Target columns: key, data columns..., seq_col.
    - keep only the latest change per key in the batch (highest seq)
    - 'D' deletes the target row; 'I'/'U' upsert it
    - ignore a change whose seq is <= the target row's seq (stale/replayed)
    - a delete for a key not in the target is a no-op
    """
    raise NotImplementedError
