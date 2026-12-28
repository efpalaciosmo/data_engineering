"""Module 07 exercises: stream sketches from MMDS chapter 4 (pure Python)."""

from __future__ import annotations

import hashlib  # noqa: F401
import math  # noqa: F401
import random
from collections.abc import Iterable


def _hash64(item: object, seed: int = 0) -> int:
    """Deterministic 64-bit hash (do not use built-in hash(), it is salted per process)."""
    digest = hashlib.blake2b(f"{seed}:{item}".encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big")


def reservoir_sample(stream: Iterable, k: int, rng: random.Random) -> list:
    """Uniform sample of size k (Algorithm R). If the stream has < k items, return them all."""
    raise NotImplementedError


class BloomFilter:
    def __init__(self, m: int, k: int):
        """m bits, k hash functions (use _hash64(item, seed=i) for i in range(k))."""
        raise NotImplementedError

    def add(self, item: object) -> None:
        raise NotImplementedError

    def __contains__(self, item: object) -> bool:
        raise NotImplementedError

    @staticmethod
    def expected_fpr(m: int, k: int, n: int) -> float:
        """(1 - e^(-k n / m))^k"""
        raise NotImplementedError


class HyperLogLog:
    def __init__(self, p: int = 12):
        """2**p registers. Use the first p bits of _hash64(item) as the register index and the
        position of the leftmost 1-bit in the remaining 64-p bits (1-based) as the rank."""
        raise NotImplementedError

    def add(self, item: object) -> None:
        raise NotImplementedError

    def count(self) -> float:
        """Raw estimate alpha_m * m^2 / sum(2^-M[j]), with the small-range correction
        (linear counting m*ln(m/V) when estimate <= 2.5m and V = #zero registers > 0).
        alpha_m = 0.7213 / (1 + 1.079 / m)."""
        raise NotImplementedError

    def merge(self, other: HyperLogLog) -> HyperLogLog:
        """Return a new sketch: register-wise max (same p required)."""
        raise NotImplementedError
