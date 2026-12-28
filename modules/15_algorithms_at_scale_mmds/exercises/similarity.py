"""Module 15 exercises: shingling, MinHash and LSH (MMDS ch. 3)."""

from __future__ import annotations

import random  # noqa: F401
import zlib  # noqa: F401
from itertools import combinations  # noqa: F401

PRIME = 2_147_483_647  # 2**31 - 1


def shingles(text: str, k: int) -> set[str]:
    """Character k-shingles of the text lowercased with runs of whitespace collapsed to one space.
    A text shorter than k yields {text} (if non-empty) else set()."""
    raise NotImplementedError


def jaccard(a: set, b: set) -> float:
    """|a & b| / |a | b|; define jaccard(empty, empty) = 1.0."""
    raise NotImplementedError


def minhash_signature(items: set, num_hashes: int, seed: int = 0) -> list[int]:
    """Map each item to an int with zlib.crc32(str(item).encode()); draw (a, b) pairs with
    random.Random(seed): a in [1, PRIME-1], b in [0, PRIME-1]; h_i(x) = (a*x + b) % PRIME.
    Return [min over items of h_i(x) for each i]. Empty set -> [PRIME] * num_hashes."""
    raise NotImplementedError


def estimate_jaccard(sig1: list[int], sig2: list[int]) -> float:
    raise NotImplementedError


def lsh_candidates(signatures: dict[str, list[int]], bands: int, rows: int) -> set[tuple[str, str]]:
    """Banding technique. Return pairs (id1, id2) with id1 < id2 that share at least one band
    bucket (a band's bucket key is the tuple of its rows)."""
    raise NotImplementedError


def candidate_probability(s: float, bands: int, rows: int) -> float:
    """1 - (1 - s**rows) ** bands"""
    raise NotImplementedError
