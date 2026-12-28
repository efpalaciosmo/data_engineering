"""Module 02 · easy exercises. Lessons: 01 (iterators, collections) and 03 (messy data).

Replace each `raise NotImplementedError` with your code, then run:
    uv run pytest modules/02_python_for_data_engineering -k easy
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def normalize_email(value: str | None) -> str | None:
    """Lower-case and strip an email. Return None for None or for a string that is empty after stripping.

        normalize_email('  CAMILA@Mail.com ') == 'camila@mail.com'
        normalize_email('   ') is None
    """
    raise NotImplementedError


def parse_amount(text: str | None) -> Decimal | None:
    """Parse money stored as text into a Decimal with 2 decimals, or None if it can't be parsed.

    Strip spaces and remove thousands commas first. Never raise.

        parse_amount(' 30.5 ') == Decimal('30.50')
        parse_amount('1,000') == Decimal('1000.00')
        parse_amount('N/A') is None
    """
    raise NotImplementedError


def parse_date(text: str | None, formats: Iterable[str] = ("%Y-%m-%d", "%d/%m/%Y")) -> date | None:
    """Try each format in order with datetime.strptime and return a date, or None if none matches.

        parse_date('31/01/2024') == date(2024, 1, 31)
        parse_date('yesterday') is None
    """
    raise NotImplementedError


def count_by(records: Iterable[dict], key: str) -> dict[Any, int]:
    """Count records per value of `key` (a missing key counts as None). Hint: collections.Counter.

        count_by([{'s': 'a'}, {'s': 'b'}, {'s': 'a'}], 's') == {'a': 2, 'b': 1}
    """
    raise NotImplementedError


def sum_by(records: Iterable[dict], key: str, value: str) -> dict[Any, float]:
    """Sum `value` per `key`, skipping records whose value is None or missing.

        sum_by([{'k': 'x', 'v': 2}, {'k': 'x', 'v': 3}, {'k': 'y', 'v': None}], 'k', 'v') == {'x': 5}
    """
    raise NotImplementedError


def dedupe_keep_last(records: Iterable[dict], key: str) -> list[dict]:
    """Keep one record per `key`: the LAST one seen. Keys stay in the order they were FIRST seen.

        dedupe_keep_last([{'id': 1, 'v': 'a'}, {'id': 2, 'v': 'b'}, {'id': 1, 'v': 'c'}], 'id')
        == [{'id': 1, 'v': 'c'}, {'id': 2, 'v': 'b'}]
    """
    raise NotImplementedError
