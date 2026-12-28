"""Module 02 · medium exercises. Lessons 01 to 03.

Replace each `raise NotImplementedError` with your code, then run:
    uv run pytest modules/02_python_for_data_engineering -k medium
"""

from __future__ import annotations

import csv
from collections import deque
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta
from typing import Any


def read_csv_rows(path: str) -> Iterator[dict[str, str | None]]:
    """Stream a CSV file as dicts, one row at a time (a generator: don't read the whole file).

    Use csv.DictReader. Strip spaces from header names and values; turn empty values into None;
    skip rows where every value is empty.
    """
    raise NotImplementedError


def latest_per_key(records: Iterable[dict], key: str, ts: str, tiebreak: str) -> dict[Any, dict]:
    """Return {key value: record} keeping, for each key, the record with the greatest `ts`.
    If two records tie on `ts`, keep the one with the greatest `tiebreak`. (SQL lesson 5 in Python.)
    """
    raise NotImplementedError


def sessionize(timestamps: Iterable[datetime], gap_minutes: int = 30) -> list[int]:
    """Given sorted timestamps of ONE user, return the session number of each (starting at 1).
    A new session starts at the first event or when the gap to the previous event is MORE than
    `gap_minutes`. (SQL lesson 8 in Python.)

        10:00, 10:10, 10:45, 12:00  ->  [1, 1, 2, 3]   with gap_minutes=30
    """
    raise NotImplementedError


def moving_average(values: Iterable[float], window: int) -> list[float]:
    """Moving average of the last `window` values (fewer at the start), rounded to 2 decimals.
    One pass, O(1) work per value (keep a running total; collections.deque helps).
    Raise ValueError if window < 1.

        moving_average([10, 20, 30, 40], 2) == [10.0, 15.0, 25.0, 35.0]
    """
    raise NotImplementedError


def diff_records(source: Iterable[dict], target: Iterable[dict], key: str) -> dict[str, list]:
    """Compare two lists of records by `key` and return
    {'missing_in_target': [...], 'unexpected_in_target': [...], 'changed': [...]}, each a SORTED list
    of keys. 'changed' = the key is in both but the records are not equal.
    """
    raise NotImplementedError


def explode(record: dict, field: str) -> list[dict]:
    """Turn one record with a list field into one row per list item (like Spark's explode).
    Dict items become columns named 'field.subkey'; other items keep the name `field`.
    An empty or missing list gives [].

        explode({'id': 1, 'items': [{'sku': 'a', 'qty': 2}]}, 'items')
        == [{'id': 1, 'items.sku': 'a', 'items.qty': 2}]
    """
    raise NotImplementedError
