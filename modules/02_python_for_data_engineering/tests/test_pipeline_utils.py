import json
import os

import pytest

from de_course.exercises import load

m = load("02_python_for_data_engineering", "pipeline_utils.py")


def test_chunked_lazy_and_sizes():
    assert list(m.chunked(range(5), 2)) == [[0, 1], [2, 3], [4]]
    assert list(m.chunked([], 3)) == []

    def infinite():
        i = 0
        while True:
            yield i
            i += 1

    gen = m.chunked(infinite(), 3)  # must not hang
    assert next(gen) == [0, 1, 2]
    with pytest.raises(ValueError):
        list(m.chunked([1], 0))


def test_retry_backoff_and_reraise():
    sleeps, calls = [], {"n": 0}

    @m.retry(max_attempts=4, base_delay=0.5, exceptions=(ConnectionError,), sleep=sleeps.append)
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("boom")
        return "ok"

    assert flaky() == "ok"
    assert sleeps == [0.5, 1.0]

    sleeps.clear()

    @m.retry(max_attempts=3, base_delay=1, exceptions=(ConnectionError,), sleep=sleeps.append)
    def always():
        raise ConnectionError("down")

    with pytest.raises(ConnectionError):
        always()
    assert sleeps == [1, 2]

    @m.retry(max_attempts=5, exceptions=(ConnectionError,), sleep=sleeps.append)
    def wrong():
        raise ValueError("not transient")

    sleeps.clear()
    with pytest.raises(ValueError):
        wrong()
    assert sleeps == []


def test_parse_jsonl_quarantine():
    lines = ['{"id": 1}', "", "   ", "{bad json", "[1, 2]", '{"id": 2, "x": {"y": 3}}']
    records, errors = m.parse_jsonl(lines)
    assert records == [{"id": 1}, {"id": 2, "x": {"y": 3}}]
    assert errors == [(4, "{bad json"), (5, "[1, 2]")]


def test_flatten():
    rec = {"a": {"b": 1, "c": {"d": 2}}, "e": [1, {"f": 2}], "g": {}, "h": None}
    assert m.flatten(rec) == {"a.b": 1, "a.c.d": 2, "e": [1, {"f": 2}], "h": None}
    assert m.flatten({"a": {"b": 1}}, sep="__") == {"a__b": 1}


def test_validate():
    schema = {"id": int, "email": str, "score": float, "active": bool}
    required = {"id", "email"}
    assert m.validate({"id": 1, "email": "a@x", "score": 1.5}, schema, required) == []
    errs = m.validate({"id": True, "score": "high", "extra": 1}, schema, required)
    assert errs == ["missing: email", "type: id", "type: score"]
    assert m.validate({"id": None, "email": "x"}, schema, required) == ["missing: id"]


def test_incremental_state_idempotent(tmp_path):
    state = tmp_path / "state" / "files.json"
    s = m.IncrementalFileState(str(state))
    landing = {"b.json": 2.0, "a.json": 1.0}
    assert s.pending(landing) == ["a.json", "b.json"]
    s.commit(landing)
    assert json.loads(state.read_text()) == landing

    # rerun with no new files -> nothing to do (idempotent)
    s2 = m.IncrementalFileState(str(state))
    assert s2.pending(landing) == []

    # one new file, one re-uploaded file
    landing2 = {"a.json": 1.0, "b.json": 5.0, "c.json": 3.0}
    assert s2.pending(landing2) == ["c.json", "b.json"]
    s2.commit({"c.json": 3.0})
    assert s2.pending(landing2) == ["b.json"]
    # no temp files left behind
    assert sorted(os.listdir(state.parent)) == ["files.json"]
