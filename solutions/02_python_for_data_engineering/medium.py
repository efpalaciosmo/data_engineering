"""Module 02 · medium exercises (lessons 1 to 3). Reference solutions."""

from __future__ import annotations

import csv
from collections import deque
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta
from typing import Any


def read_csv_rows(path: str) -> Iterator[dict[str, str | None]]:
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not any((v or "").strip() for v in row.values()):
                continue
            yield {k.strip(): ((v.strip() or None) if v is not None else None) for k, v in row.items()}


def latest_per_key(records: Iterable[dict], key: str, ts: str, tiebreak: str) -> dict[Any, dict]:
    best: dict[Any, dict] = {}
    for r in records:
        current = best.get(r[key])
        if current is None or (r[ts], r[tiebreak]) > (current[ts], current[tiebreak]):
            best[r[key]] = r
    return best


def sessionize(timestamps: Iterable[datetime], gap_minutes: int = 30) -> list[int]:
    sessions: list[int] = []
    previous: datetime | None = None
    number = 0
    for ts in timestamps:
        if previous is None or ts - previous > timedelta(minutes=gap_minutes):
            number += 1
        sessions.append(number)
        previous = ts
    return sessions


def moving_average(values: Iterable[float], window: int) -> list[float]:
    if window < 1:
        raise ValueError("window must be >= 1")
    recent: deque[float] = deque(maxlen=window)
    total = 0.0
    out: list[float] = []
    for v in values:
        if len(recent) == window:
            total -= recent[0]
        recent.append(v)
        total += v
        out.append(round(total / len(recent), 2))
    return out


def diff_records(source: Iterable[dict], target: Iterable[dict], key: str) -> dict[str, list]:
    src = {r[key]: r for r in source}
    tgt = {r[key]: r for r in target}
    return {
        "missing_in_target": sorted(k for k in src if k not in tgt),
        "unexpected_in_target": sorted(k for k in tgt if k not in src),
        "changed": sorted(k for k in src if k in tgt and src[k] != tgt[k]),
    }


def explode(record: dict, field: str) -> list[dict]:
    items = record.get(field) or []
    base = {k: v for k, v in record.items() if k != field}
    rows = []
    for item in items:
        row = dict(base)
        if isinstance(item, dict):
            row.update({f"{field}.{k}": v for k, v in item.items()})
        else:
            row[field] = item
        rows.append(row)
    return rows
