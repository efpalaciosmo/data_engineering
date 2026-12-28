import random

import numpy as np
import pytest

from de_course.exercises import load

sim = load("15_algorithms_at_scale_mmds", "similarity.py")
pr = load("15_algorithms_at_scale_mmds", "pagerank.py")


def test_shingles_and_jaccard():
    assert sim.shingles("abcd", 2) == {"ab", "bc", "cd"}
    assert sim.shingles("A  b", 2) == {"a ", " b"}
    assert sim.shingles("ab", 5) == {"ab"} and sim.shingles("", 3) == set()
    assert sim.jaccard({1, 2, 3}, {2, 3, 4}) == 0.5 and sim.jaccard(set(), set()) == 1.0


def test_minhash_estimates_jaccard():
    rng = random.Random(1)
    universe = list(range(10_000))
    a = set(rng.sample(universe, 400))
    b = set(list(a)[:300]) | set(rng.sample(universe, 100))
    true_j = sim.jaccard(a, b)
    s1, s2 = sim.minhash_signature(a, 400, seed=7), sim.minhash_signature(b, 400, seed=7)
    assert len(s1) == 400 and s1 == sim.minhash_signature(a, 400, seed=7)
    assert abs(sim.estimate_jaccard(s1, s2) - true_j) < 0.07


def test_lsh_finds_near_duplicates():
    docs = {
        "d1": "Calle 10 # 43-20 Medellin Antioquia Efrain Palacios",
        "d2": "calle 10 #43-20 medellin antioquia efrain palacios",
        "d3": "Carrera 7 # 32-16 Bogota Cundinamarca Maria Lopez",
        "d4": "Avenida 6N # 25-60 Cali Valle Juan Perez",
    }
    sigs = {k: sim.minhash_signature(sim.shingles(v, 3), 100, seed=3) for k, v in docs.items()}
    cands = sim.lsh_candidates(sigs, bands=20, rows=5)
    assert ("d1", "d2") in cands
    assert all(a < b for a, b in cands)
    assert ("d3", "d4") not in cands
    assert sim.candidate_probability(0.8, 20, 5) == pytest.approx(1 - (1 - 0.8**5) ** 20)
    assert sim.candidate_probability(0.2, 20, 5) < 0.01


def numpy_pagerank(edges, n, beta=0.85):
    m = np.zeros((n, n))
    out = {}
    for s, d in set(edges):
        out.setdefault(s, set()).add(d)
    for s, ds in out.items():
        for d in ds:
            m[d, s] = 1 / len(ds)
    for j in range(n):
        if j not in out:
            m[:, j] = 1 / n
    g = beta * m + (1 - beta) / n
    vals, vecs = np.linalg.eig(g)
    v = np.real(vecs[:, np.argmax(np.real(vals))])
    return v / v.sum()


def test_pagerank_matches_numpy():
    edges = [(0, 1), (0, 2), (1, 2), (2, 0), (3, 2), (2, 3), (4, 4), (1, 5)]  # 5 is a dead end, 4 a spider trap
    got = pr.pagerank(edges, 6)
    assert sum(got) == pytest.approx(1.0)
    assert np.allclose(got, numpy_pagerank(edges, 6), atol=1e-8)
