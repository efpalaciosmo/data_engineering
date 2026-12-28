"""Module 02 · easy exercises (lesson 1 and 3). Reference solutions."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def parse_amount(text: str | None) -> Decimal | None:
    if text is None:
        return None
    cleaned = text.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def parse_date(text: str | None, formats: Iterable[str] = ("%Y-%m-%d", "%d/%m/%Y")) -> date | None:
    if text is None:
        return None
    for fmt in formats:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    return None


def count_by(records: Iterable[dict], key: str) -> dict[Any, int]:
    return dict(Counter(r.get(key) for r in records))


def sum_by(records: Iterable[dict], key: str, value: str) -> dict[Any, float]:
    totals: dict[Any, float] = defaultdict(float)
    for r in records:
        if r.get(value) is not None:
            totals[r.get(key)] += r[value]
    return dict(totals)


def dedupe_keep_last(records: Iterable[dict], key: str) -> list[dict]:
    latest: dict[Any, dict] = {}
    for r in records:
        latest[r[key]] = r  # dicts keep first insertion order; reassigning keeps the position
    return list(latest.values())
