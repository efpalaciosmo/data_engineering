from datetime import date

import pytest

from de_course.exercises import load

m = load("08_orchestration", "mini_orchestrator.py")


def test_topological_order():
    deps = {"gold": {"silver_a", "silver_b"}, "silver_a": {"bronze"}, "silver_b": {"bronze"}}
    assert m.topological_order(deps) == ["bronze", "silver_a", "silver_b", "gold"]
    with pytest.raises(m.CycleError):
        m.topological_order({"a": {"b"}, "b": {"c"}, "c": {"a"}})


def test_run_dag_retries_and_propagation():
    calls = {"flaky": 0}

    def flaky():
        calls["flaky"] += 1
        if calls["flaky"] < 2:
            raise RuntimeError("transient")

    def boom():
        raise RuntimeError("bad data")

    tasks = {"extract": lambda: None, "flaky": flaky, "boom": boom, "report": lambda: None, "after_flaky": lambda: None}
    deps = {"flaky": {"extract"}, "boom": {"extract"}, "report": {"boom", "flaky"}, "after_flaky": {"flaky"}}
    status = m.run_dag(tasks, deps, max_retries=1)
    assert status == {
        "extract": "success", "flaky": "success", "boom": "failed",
        "report": "upstream_failed", "after_flaky": "success",
    }
    assert calls["flaky"] == 2


def test_backfill_partitions():
    got = m.backfill_partitions(date(2024, 2, 27), date(2024, 3, 2), {date(2024, 2, 28), date(2024, 3, 1)})
    assert got == [date(2024, 2, 27), date(2024, 2, 29), date(2024, 3, 2)]
