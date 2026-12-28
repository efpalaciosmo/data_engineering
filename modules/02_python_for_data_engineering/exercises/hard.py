"""Module 02 · hard exercises. Lessons 02 and 04.

The other hard exercises are in pipeline_utils.py (retry, parse_jsonl, flatten, validate,
IncrementalFileState, chunked). Run:
    uv run pytest modules/02_python_for_data_engineering -k "hard or pipeline"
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
    """Walk a cursor-paginated API and yield every item, one at a time.

    `fetch_page(cursor)` returns {'items': [...], 'next_cursor': str | None}; the first call uses
    cursor=None and you stop when next_cursor is empty. If fetch_page raises TransientError, retry
    that SAME page up to `max_attempts` attempts in total, sleeping base_delay * 2**(attempt-1)
    between attempts (use the `sleep` argument, so tests don't wait). After the last attempt,
    let the error propagate. Any other exception is not retried.
    """
    raise NotImplementedError


def atomic_write_json(path: str, obj: Any) -> None:
    """Write `obj` as JSON to `path` so that readers never see a half-written file.

    Write to a temporary file in the SAME directory, then os.replace() it over `path`. If anything
    fails, `path` keeps its old content and no temporary file is left behind.
    """
    raise NotImplementedError


def merge_upsert(target: dict[Any, dict], updates: list[dict], key: str, ts: str) -> dict[str, int]:
    """Upsert `updates` into `target` ({key value: record}) in place, like a Delta MERGE.

    - If `updates` has several rows for one key, only the one with the greatest `ts` counts.
    - New key -> insert. Existing key with a NEWER ts and different values -> replace.
      Otherwise (older or same ts, or identical) -> leave it.
    Return {'inserted': n, 'updated': n, 'unchanged': n}. Running it twice with the same updates must
    change nothing the second time (idempotent).
    """
    raise NotImplementedError


def scd2_apply(history: list[dict], snapshot: dict[Any, dict], key: str, attrs: list[str], as_of: str) -> list[dict]:
    """Apply today's snapshot ({key value: {attr: value}}) to an SCD2 history list and return the new
    history sorted by (key, valid_from). Don't modify the input list.

    History rows look like {key: 1, 'city': 'Bogota', 'valid_from': '2024-01-01', 'valid_to': None};
    the open row (valid_to None) is the current version.
    - key not in history -> add an open row valid from `as_of`.
    - any of `attrs` changed -> close the current row (valid_to = as_of) and add a new open row.
    - nothing changed -> leave it. Keys missing from the snapshot are left as they are.
    """
    raise NotImplementedError
