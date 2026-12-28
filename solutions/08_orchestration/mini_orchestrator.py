"""Reference solutions for module 08."""

from __future__ import annotations

import heapq
from collections.abc import Callable
from datetime import date, timedelta


class CycleError(ValueError):
    pass


def topological_order(deps: dict[str, set[str]]) -> list[str]:
    nodes = set(deps) | {d for ds in deps.values() for d in ds}
    indegree = {n: len(deps.get(n, ())) for n in nodes}
    children: dict[str, list[str]] = {n: [] for n in nodes}
    for task, ds in deps.items():
        for d in ds:
            children[d].append(task)
    ready = [n for n, k in indegree.items() if k == 0]
    heapq.heapify(ready)  # Kahn's algorithm with a min-heap -> alphabetical tie-break
    order = []
    while ready:
        n = heapq.heappop(ready)
        order.append(n)
        for c in children[n]:
            indegree[c] -= 1
            if indegree[c] == 0:
                heapq.heappush(ready, c)
    if len(order) != len(nodes):
        raise CycleError(f"cycle among {sorted(nodes - set(order))}")
    return order


def run_dag(tasks: dict[str, Callable[[], None]], deps: dict[str, set[str]], max_retries: int = 0) -> dict[str, str]:
    status: dict[str, str] = {}
    for name in topological_order({t: deps.get(t, set()) for t in tasks} | deps):
        if any(status.get(d) != "success" for d in deps.get(name, ())):
            status[name] = "upstream_failed"
            continue
        for _attempt in range(1 + max_retries):
            try:
                tasks[name]()
                status[name] = "success"
                break
            except Exception:  # noqa: BLE001 - an orchestrator must catch everything
                status[name] = "failed"
    return status


def backfill_partitions(start: date, end: date, done: set[date]) -> list[date]:
    days = (end - start).days + 1
    return [d for d in (start + timedelta(i) for i in range(days)) if d not in done]
