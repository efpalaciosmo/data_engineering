"""Tests for the easy, medium and hard exercise files of module 02."""

import json
import os
from datetime import date, datetime
from decimal import Decimal

import pytest

from de_course.exercises import load

MOD = "02_python_for_data_engineering"
easy = load(MOD, "easy.py")
medium = load(MOD, "medium.py")
hard = load(MOD, "hard.py")


# ---------- easy ----------
def test_easy_normalize_email():
    assert easy.normalize_email("  CAMILA@Mail.com ") == "camila@mail.com"
    assert easy.normalize_email("ana@mail.com") == "ana@mail.com"
    assert easy.normalize_email("   ") is None
    assert easy.normalize_email(None) is None


def test_easy_parse_amount():
    assert easy.parse_amount(" 30.5 ") == Decimal("30.50")
    assert easy.parse_amount("1,000") == Decimal("1000.00")
    assert easy.parse_amount("75") == Decimal("75.00")
    for bad in ("N/A", "", None, "12abc"):
        assert easy.parse_amount(bad) is None


def test_easy_parse_date():
    assert easy.parse_date("2024-01-31") == date(2024, 1, 31)
    assert easy.parse_date("31/01/2024") == date(2024, 1, 31)
    assert easy.parse_date("yesterday") is None
    assert easy.parse_date(None) is None
    assert easy.parse_date("01-31-2024", formats=["%m-%d-%Y"]) == date(2024, 1, 31)


def test_easy_count_by():
    rows = [{"s": "a"}, {"s": "b"}, {"s": "a"}, {}]
    assert easy.count_by(rows, "s") == {"a": 2, "b": 1, None: 1}
    assert easy.count_by([], "s") == {}


def test_easy_sum_by():
    rows = [{"k": "x", "v": 2}, {"k": "x", "v": 3}, {"k": "y", "v": None}, {"k": "z"}, {"k": "w", "v": 1.5}]
    assert easy.sum_by(rows, "k", "v") == {"x": 5, "w": 1.5}


def test_easy_dedupe_keep_last():
    rows = [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}, {"id": 1, "v": "c"}, {"id": 3, "v": "d"}]
    assert easy.dedupe_keep_last(rows, "id") == [{"id": 1, "v": "c"}, {"id": 2, "v": "b"}, {"id": 3, "v": "d"}]


# ---------- medium ----------
def test_medium_read_csv_rows(tmp_path):
    p = tmp_path / "in.csv"
    p.write_text(" id , name ,city\n1, Ana ,Bogota\n,,\n2,Luis,\n")
    rows = medium.read_csv_rows(str(p))
    assert not isinstance(rows, list), "return a generator (use yield), not a list"
    assert list(rows) == [{"id": "1", "name": "Ana", "city": "Bogota"}, {"id": "2", "name": "Luis", "city": None}]


def test_medium_latest_per_key():
    rows = [
        {"id": 1, "ts": 1, "seq": 1, "v": "a"},
        {"id": 1, "ts": 3, "seq": 2, "v": "b"},
        {"id": 1, "ts": 3, "seq": 3, "v": "c"},
        {"id": 2, "ts": 2, "seq": 4, "v": "d"},
        {"id": 2, "ts": 1, "seq": 5, "v": "e"},
    ]
    got = medium.latest_per_key(rows, "id", "ts", "seq")
    assert {k: r["v"] for k, r in got.items()} == {1: "c", 2: "d"}
    assert {k: r["v"] for k, r in medium.latest_per_key(list(reversed(rows)), "id", "ts", "seq").items()} == {
        1: "c",
        2: "d",
    }


def test_medium_sessionize():
    t = lambda s: datetime.fromisoformat("2024-01-01 " + s)  # noqa: E731
    ts = [t("10:00"), t("10:10"), t("10:40"), t("10:45"), t("12:00")]
    assert medium.sessionize(ts) == [1, 1, 1, 1, 2]
    assert medium.sessionize([t("10:00"), t("10:31")], gap_minutes=30) == [1, 2]
    assert medium.sessionize([]) == []


def test_medium_moving_average():
    assert medium.moving_average([10, 20, 30, 40], 2) == [10.0, 15.0, 25.0, 35.0]
    assert medium.moving_average([1, 2, 4], 3) == [1.0, 1.5, 2.33]
    assert medium.moving_average([], 3) == []
    with pytest.raises(ValueError):
        medium.moving_average([1], 0)
    big = medium.moving_average(range(200_000), 50)  # must be O(n): finishes instantly
    assert big[-1] == pytest.approx(199_974.5)


def test_medium_diff_records():
    src = [{"id": 1, "a": 10}, {"id": 2, "a": 20}, {"id": 3, "a": 30}, {"id": 4, "a": None}]
    tgt = [{"id": 1, "a": 10}, {"id": 2, "a": 25}, {"id": 4, "a": None}, {"id": 5, "a": 50}]
    assert medium.diff_records(src, tgt, "id") == {
        "missing_in_target": [3],
        "unexpected_in_target": [5],
        "changed": [2],
    }


def test_medium_explode():
    rec = {"id": 1, "items": [{"sku": "a", "qty": 2}, {"sku": "b", "qty": 1}]}
    assert medium.explode(rec, "items") == [
        {"id": 1, "items.sku": "a", "items.qty": 2},
        {"id": 1, "items.sku": "b", "items.qty": 1},
    ]
    assert medium.explode({"id": 2, "tags": ["x", "y"]}, "tags") == [{"id": 2, "tags": "x"}, {"id": 2, "tags": "y"}]
    assert medium.explode({"id": 3, "items": []}, "items") == []
    assert medium.explode({"id": 4}, "items") == []


# ---------- hard ----------
def test_hard_extract_paginated_with_retries():
    pages = {None: {"items": [1, 2], "next_cursor": "p2"}, "p2": {"items": [3], "next_cursor": "p3"},
             "p3": {"items": [4, 5], "next_cursor": None}}
    calls, sleeps = [], []
    failures = {"p2": 2}

    def fetch(cursor):
        calls.append(cursor)
        if failures.get(cursor, 0) > 0:
            failures[cursor] -= 1
            raise hard.TransientError("503")
        return pages[cursor]

    gen = hard.extract_paginated(fetch, max_attempts=3, base_delay=0.5, sleep=sleeps.append)
    assert next(gen) == 1 and calls == [None], "yield items lazily, page by page"
    assert list(gen) == [2, 3, 4, 5]
    assert calls == [None, "p2", "p2", "p2", "p3"]
    assert sleeps == [0.5, 1.0]


def test_hard_extract_paginated_gives_up():
    def always_fails(cursor):
        raise hard.TransientError("429")

    sleeps = []
    with pytest.raises(hard.TransientError):
        list(hard.extract_paginated(always_fails, max_attempts=3, base_delay=1, sleep=sleeps.append))
    assert sleeps == [1, 2]

    def broken(cursor):
        raise KeyError("bug")

    with pytest.raises(KeyError):
        list(hard.extract_paginated(broken, sleep=sleeps.append))
    assert sleeps == [1, 2], "don't retry non-transient errors"


def test_hard_atomic_write_json(tmp_path, monkeypatch):
    p = tmp_path / "state.json"
    hard.atomic_write_json(str(p), {"b": 1, "a": [1, 2]})
    assert json.loads(p.read_text()) == {"b": 1, "a": [1, 2]}

    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(json, "dump", boom)
    with pytest.raises(OSError):
        hard.atomic_write_json(str(p), {"new": True})
    monkeypatch.undo()
    assert json.loads(p.read_text()) == {"b": 1, "a": [1, 2]}, "old content must survive a failed write"
    assert os.listdir(tmp_path) == ["state.json"], "no temporary files left behind"


def test_hard_merge_upsert_idempotent():
    target = {1: {"id": 1, "ts": 1, "v": "a"}, 2: {"id": 2, "ts": 5, "v": "b"}}
    updates = [
        {"id": 1, "ts": 2, "v": "a2"},
        {"id": 1, "ts": 3, "v": "a3"},  # newest for key 1
        {"id": 2, "ts": 4, "v": "old"},  # older than target: ignored
        {"id": 3, "ts": 1, "v": "c"},
    ]
    assert hard.merge_upsert(target, updates, "id", "ts") == {"inserted": 1, "updated": 1, "unchanged": 1}
    assert {k: r["v"] for k, r in target.items()} == {1: "a3", 2: "b", 3: "c"}
    assert hard.merge_upsert(target, updates, "id", "ts") == {"inserted": 0, "updated": 0, "unchanged": 3}
    assert {k: r["v"] for k, r in target.items()} == {1: "a3", 2: "b", 3: "c"}


def test_hard_scd2_apply():
    history = [
        {"id": 1, "city": "Bogota", "valid_from": "2024-01-01", "valid_to": "2024-02-01"},
        {"id": 1, "city": "Cali", "valid_from": "2024-02-01", "valid_to": None},
        {"id": 2, "city": "Medellin", "valid_from": "2024-01-01", "valid_to": None},
    ]
    original = [dict(r) for r in history]
    snapshot = {1: {"city": "Bogota"}, 2: {"city": "Medellin"}, 3: {"city": "Lima"}}
    got = hard.scd2_apply(history, snapshot, "id", ["city"], "2024-03-01")
    assert history == original, "don't modify the input"
    assert got == [
        {"id": 1, "city": "Bogota", "valid_from": "2024-01-01", "valid_to": "2024-02-01"},
        {"id": 1, "city": "Cali", "valid_from": "2024-02-01", "valid_to": "2024-03-01"},
        {"id": 1, "city": "Bogota", "valid_from": "2024-03-01", "valid_to": None},
        {"id": 2, "city": "Medellin", "valid_from": "2024-01-01", "valid_to": None},
        {"id": 3, "city": "Lima", "valid_from": "2024-03-01", "valid_to": None},
    ]
    assert hard.scd2_apply(got, snapshot, "id", ["city"], "2024-04-01") == got, "same snapshot again: no change"
