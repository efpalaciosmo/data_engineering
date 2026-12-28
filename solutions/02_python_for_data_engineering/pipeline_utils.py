"""Reference solutions for module 02."""

from __future__ import annotations

import functools
import json
import os
import tempfile
import time
from collections.abc import Callable, Iterable, Iterator
from itertools import islice
from typing import Any


def chunked(iterable: Iterable[Any], size: int) -> Iterator[list[Any]]:
    if size < 1:
        raise ValueError("size must be >= 1")
    it = iter(iterable)
    while batch := list(islice(it, size)):
        yield batch


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    sleep: Callable[[float], None] = time.sleep,
):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts:
                        raise
                    # In production add jitter: delay * random.uniform(0.5, 1.5)
                    sleep(base_delay * 2 ** (attempt - 1))
            raise AssertionError("unreachable")

        return wrapper

    return decorator


def parse_jsonl(lines: Iterable[str]) -> tuple[list[dict], list[tuple[int, str]]]:
    records: list[dict] = []
    errors: list[tuple[int, str]] = []
    for line_no, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            errors.append((line_no, line))
            continue
        if isinstance(value, dict):
            records.append(value)
        else:
            errors.append((line_no, line))
    return records, errors


def flatten(record: dict, sep: str = ".") -> dict:
    out: dict = {}

    def walk(prefix: str, value: Any) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                walk(f"{prefix}{sep}{k}" if prefix else str(k), v)
        else:
            out[prefix] = value

    walk("", record)
    return out


def _type_ok(value: Any, expected: type) -> bool:
    if expected is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if expected is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, expected)


def validate(record: dict, schema: dict[str, type], required: set[str]) -> list[str]:
    missing = sorted(f for f in required if record.get(f) is None)
    type_errors = sorted(
        f
        for f, t in schema.items()
        if record.get(f) is not None and not _type_ok(record[f], t)
    )
    return [f"missing: {f}" for f in missing] + [f"type: {f}" for f in type_errors]


class IncrementalFileState:
    def __init__(self, state_path: str) -> None:
        self.state_path = state_path
        self._seen: dict[str, float] = {}
        if os.path.exists(state_path):
            with open(state_path) as f:
                self._seen = json.load(f)

    def pending(self, files: dict[str, float]) -> list[str]:
        todo = [name for name, mtime in files.items() if self._seen.get(name) != mtime]
        return sorted(todo, key=lambda n: (files[n], n))

    def commit(self, files: dict[str, float]) -> None:
        self._seen.update(files)
        directory = os.path.dirname(self.state_path) or "."
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".state-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(self._seen, f, sort_keys=True)
            os.replace(tmp, self.state_path)  # atomic rename on the same filesystem
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
