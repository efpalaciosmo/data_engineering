"""Module 08 exercises: a tiny orchestrator to understand what real ones do."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date


class CycleError(ValueError):
    pass


def topological_order(deps: dict[str, set[str]]) -> list[str]:
    """``deps[task]`` = set of tasks it depends on. Tasks appearing only as dependencies count too.
    Return an order where every task comes after its dependencies; break ties alphabetically
    (deterministic). Raise CycleError on a cycle."""
    raise NotImplementedError


def run_dag(
    tasks: dict[str, Callable[[], None]], deps: dict[str, set[str]], max_retries: int = 0
) -> dict[str, str]:
    """Run tasks in topological order. A task is attempted up to 1 + max_retries times.
    Return {task: status} with status in {"success", "failed", "upstream_failed"}.
    A task whose dependency did not succeed is not run and gets "upstream_failed"."""
    raise NotImplementedError


def backfill_partitions(start: date, end: date, done: set[date]) -> list[date]:
    """Daily partitions from start to end inclusive that are not in ``done``, oldest first."""
    raise NotImplementedError
