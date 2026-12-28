"""Reference solution for module 15 (PageRank)."""

from __future__ import annotations


def pagerank(edges, n, beta=0.85, tol=1e-10, max_iter=1000):
    out: dict[int, set[int]] = {}
    for s, d in set(edges):
        out.setdefault(s, set()).add(d)
    r = [1.0 / n] * n
    for _ in range(max_iter):
        dead_mass = sum(r[i] for i in range(n) if i not in out)
        new = [(1 - beta) / n + beta * dead_mass / n] * n
        for s, ds in out.items():
            share = beta * r[s] / len(ds)
            for d in ds:
                new[d] += share
        if sum(abs(a - b) for a, b in zip(new, r, strict=True)) < tol:
            return new
        r = new
    return r
    # Spark version: ranks.join(links).flatMap(contributions).reduceByKey(add) per iteration;
    # cache `links` and co-partition it with `ranks` to avoid reshuffling the edge list every time.
