"""Module 02 · hard exercises (lessons 2 and 4). Reference solutions.

The other hard exercises are in pipeline_utils.py (retry, parse_jsonl, flatten, validate,
IncrementalFileState, chunked).
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from collections.abc import Callable, Iterator
from typing import Any


class TransientError(Exception):
    """Raised by a fetch function for errors worth retrying (HTTP 429/503, timeouts)."""


def extract_paginated(
    fetch_page: Callable[[str | None], dict],
    max_attempts: int = 3,
    base_delay: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[dict]:
    cursor: str | None = None
    while True:
        for attempt in range(1, max_attempts + 1):
            try:
                page = fetch_page(cursor)
                break
            except TransientError:
                if attempt == max_attempts:
                    raise
                sleep(base_delay * 2 ** (attempt - 1))
        yield from page.get("items", [])
        cursor = page.get("next_cursor")
        if not cursor:
            return


def atomic_write_json(path: str, obj: Any) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def merge_upsert(target: dict[Any, dict], updates: list[dict], key: str, ts: str) -> dict[str, int]:
    latest: dict[Any, dict] = {}
    for u in updates:  # dedupe the source first: one row per key, the newest wins
        if u[key] not in latest or u[ts] > latest[u[key]][ts]:
            latest[u[key]] = u
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    for k, row in latest.items():
        current = target.get(k)
        if current is None:
            target[k] = dict(row)
            counts["inserted"] += 1
        elif row[ts] > current[ts] and row != current:
            target[k] = dict(row)
            counts["updated"] += 1
        else:
            counts["unchanged"] += 1
    return counts


def scd2_apply(history: list[dict], snapshot: dict[Any, dict], key: str, attrs: list[str], as_of: str) -> list[dict]:
    out = [dict(r) for r in history]
    current = {r[key]: r for r in out if r["valid_to"] is None}
    for k, values in sorted(snapshot.items()):
        row = current.get(k)
        new_values = {a: values.get(a) for a in attrs}
        if row is not None and all(row.get(a) == new_values[a] for a in attrs):
            continue
        if row is not None:
            row["valid_to"] = as_of
        out.append({key: k, **new_values, "valid_from": as_of, "valid_to": None})
    return sorted(out, key=lambda r: (r[key], r["valid_from"]))
