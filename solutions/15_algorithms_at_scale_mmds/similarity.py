"""Reference solutions for module 15 (similarity)."""

from __future__ import annotations

import random
import re
import zlib
from collections import defaultdict
from itertools import combinations

PRIME = 2_147_483_647


def shingles(text: str, k: int) -> set[str]:
    t = re.sub(r"\s+", " ", text.lower())
    if len(t) < k:
        return {t} if t else set()
    return {t[i : i + k] for i in range(len(t) - k + 1)}


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def minhash_signature(items: set, num_hashes: int, seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    params = [(rng.randint(1, PRIME - 1), rng.randint(0, PRIME - 1)) for _ in range(num_hashes)]
    xs = [zlib.crc32(str(i).encode()) for i in items]
    if not xs:
        return [PRIME] * num_hashes
    return [min((a * x + b) % PRIME for x in xs) for a, b in params]


def estimate_jaccard(sig1: list[int], sig2: list[int]) -> float:
    return sum(x == y for x, y in zip(sig1, sig2, strict=True)) / len(sig1)


def lsh_candidates(signatures: dict[str, list[int]], bands: int, rows: int) -> set[tuple[str, str]]:
    candidates: set[tuple[str, str]] = set()
    for band in range(bands):
        buckets: dict[tuple, list[str]] = defaultdict(list)
        for doc_id, sig in signatures.items():
            buckets[tuple(sig[band * rows : (band + 1) * rows])].append(doc_id)
        for ids in buckets.values():
            candidates.update(tuple(sorted(p)) for p in combinations(ids, 2))
    return candidates


def candidate_probability(s: float, bands: int, rows: int) -> float:
    return 1 - (1 - s**rows) ** bands
