import random

from de_course.exercises import load

s = load("07_streaming", "sketches.py")


def test_reservoir_small_and_uniform():
    assert sorted(s.reservoir_sample(range(3), 5, random.Random(0))) == [0, 1, 2]
    counts = [0] * 10
    for seed in range(4000):
        for x in s.reservoir_sample(range(10), 3, random.Random(seed)):
            counts[x] += 1
    # each item should be picked ~ 4000 * 3/10 = 1200 times
    assert all(1050 < c < 1350 for c in counts), counts


def test_bloom_no_false_negatives_and_fpr():
    bf = s.BloomFilter(m=10_000, k=7)
    for i in range(1000):
        bf.add(f"user-{i}")
    assert all(f"user-{i}" in bf for i in range(1000))
    fp = sum(f"other-{i}" in bf for i in range(20_000)) / 20_000
    theory = s.BloomFilter.expected_fpr(10_000, 7, 1000)
    assert abs(theory - 0.0082) < 0.001
    assert fp < 3 * theory + 0.002


def test_hyperloglog_accuracy_and_merge():
    a, b = s.HyperLogLog(p=12), s.HyperLogLog(p=12)
    for i in range(50_000):
        a.add(i)
    for i in range(25_000, 80_000):
        b.add(i)
    assert abs(a.count() - 50_000) / 50_000 < 0.05
    merged = a.merge(b)
    assert abs(merged.count() - 80_000) / 80_000 < 0.05
    small = s.HyperLogLog(p=10)
    for i in range(100):
        small.add(i)
        small.add(i)  # duplicates do not count
    assert abs(small.count() - 100) < 10
