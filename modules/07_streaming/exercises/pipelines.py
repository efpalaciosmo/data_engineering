"""Module 07 exercises: streaming pipelines, from windows to foreachBatch.

Batch-friendly ones first. Lessons 1 to 3 cover everything you need.
"""

from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: F401


def sliding_revenue(events: DataFrame, window: str, slide: str) -> DataFrame:
    """Sum ``amount`` per sliding event-time window.

    ``events`` has ``event_time`` (timestamp) and ``amount`` (double). Output columns:
    ``window_start``, ``window_end``, ``revenue``.
    """
    raise NotImplementedError


def user_sessions(events: DataFrame, gap: str) -> DataFrame:
    """One row per session of each user; a session ends after ``gap`` without events.

    ``events`` has ``user`` (string) and ``event_time`` (timestamp). Output columns:
    ``user``, ``session_start``, ``session_end``, ``events``.
    """
    raise NotImplementedError


def running_counts(spark: SparkSession, source_dir: str, schema: str, column: str, query_name: str) -> DataFrame:
    """Stream the JSON files in ``source_dir`` and return the count per value of ``column``.

    Use the memory sink named ``query_name``, the output mode that keeps the whole result and an
    ``availableNow`` trigger. Return the in-memory table (columns ``column`` and ``count``).
    """
    raise NotImplementedError


def enrich_sales(sales: DataFrame, products: DataFrame) -> DataFrame:
    """Add ``category`` from the static ``products`` to a stream of sales, joining on ``product_id``.

    Keep every sale; a product that does not exist gets the category ``"unknown"``. Broadcast the
    static side.
    """
    raise NotImplementedError


def dedup_events(events: DataFrame, watermark: str) -> DataFrame:
    """Drop repeated ``event_id`` values from a stream, keeping state only as long as needed.

    ``events`` is a streaming DataFrame with ``event_id`` and ``event_time``.
    """
    raise NotImplementedError


def match_payments(orders: DataFrame, payments: DataFrame, max_delay: str) -> DataFrame:
    """Stream-stream join: orders paid within ``max_delay`` (e.g. ``"15 MINUTES"``) of the order.

    ``orders(order_id, ordered_at)``, ``payments(paid_order, paid_at)``. Watermark both sides with
    ``max_delay`` and bound the join in time. Output columns: ``order_id``, ``ordered_at``, ``paid_at``.
    """
    raise NotImplementedError


def route_orders(spark: SparkSession, source_dir: str, good_path: str, bad_path: str, checkpoint: str) -> None:
    """Split a stream of orders (``order_id long, amount double``, JSON files) into two Delta tables.

    Valid rows (an id and a positive amount) go to ``good_path``, the rest (including NULL amounts)
    to ``bad_path``. Use ``foreachBatch`` with an ``availableNow`` trigger, and make both writes safe
    to replay with ``txnAppId`` / ``txnVersion``.
    """
    raise NotImplementedError
