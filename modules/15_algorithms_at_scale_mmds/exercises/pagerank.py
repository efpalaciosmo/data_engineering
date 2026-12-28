"""Module 15 exercises: PageRank with taxation and dead ends (MMDS ch. 5)."""

from __future__ import annotations


def pagerank(edges: list[tuple[int, int]], n: int, beta: float = 0.85, tol: float = 1e-10,
             max_iter: int = 1000) -> list[float]:
    """Nodes 0..n-1, edges (src, dst), duplicates ignored. Power iteration on
    r' = beta * M r + (1 - beta)/n, where the rank of dead-end nodes (no out-links) is spread evenly
    over all nodes (as if they linked to everyone). Start from uniform 1/n.
    Stop when the L1 change is < tol. Ranks sum to 1. Pure Python (no NumPy)."""
    raise NotImplementedError
