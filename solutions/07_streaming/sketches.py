"""Reference solutions for module 07 sketches (MMDS ch. 4)."""

from __future__ import annotations

import hashlib
import math
import random
from collections.abc import Iterable


def _hash64(item: object, seed: int = 0) -> int:
    digest = hashlib.blake2b(f"{seed}:{item}".encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big")


def reservoir_sample(stream: Iterable, k: int, rng: random.Random) -> list:
    sample: list = []
    for i, item in enumerate(stream):
        if i < k:
            sample.append(item)
        else:
            j = rng.randint(0, i)  # inclusive: item i survives with probability k/(i+1)
            if j < k:
                sample[j] = item
    return sample


class BloomFilter:
    def __init__(self, m: int, k: int):
        self.m, self.k = m, k
        self.bits = bytearray((m + 7) // 8)

    def _positions(self, item):
        return (_hash64(item, seed=i) % self.m for i in range(self.k))

    def add(self, item) -> None:
        for p in self._positions(item):
            self.bits[p >> 3] |= 1 << (p & 7)

    def __contains__(self, item) -> bool:
        return all(self.bits[p >> 3] & (1 << (p & 7)) for p in self._positions(item))

    @staticmethod
    def expected_fpr(m: int, k: int, n: int) -> float:
        return (1 - math.exp(-k * n / m)) ** k


class HyperLogLog:
    def __init__(self, p: int = 12):
        self.p, self.m = p, 1 << p
        self.registers = [0] * self.m

    def add(self, item) -> None:
        h = _hash64(item)
        idx = h >> (64 - self.p)
        rest = h & ((1 << (64 - self.p)) - 1)
        rank = (64 - self.p) - rest.bit_length() + 1  # leading zeros + 1
        if rank > self.registers[idx]:
            self.registers[idx] = rank

    def count(self) -> float:
        m = self.m
        alpha = 0.7213 / (1 + 1.079 / m)
        est = alpha * m * m / sum(2.0 ** -r for r in self.registers)
        zeros = self.registers.count(0)
        if est <= 2.5 * m and zeros:
            return m * math.log(m / zeros)
        return est

    def merge(self, other: HyperLogLog) -> HyperLogLog:
        if other.p != self.p:
            raise ValueError("precision mismatch")
        out = HyperLogLog(self.p)
        out.registers = [max(a, b) for a, b in zip(self.registers, other.registers, strict=True)]
        return out
