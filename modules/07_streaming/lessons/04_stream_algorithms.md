# Lesson 4 · Stream algorithms: sampling, Bloom filters, counting distinct

<!-- delta -->

**Time:** 2.5 h · **You will be able to:** prove why reservoir sampling is uniform, size a Bloom filter, and use mergeable sketches to count distinct values.

---

## 1. Why this matters

A stream is read once and does not fit in memory. These three structures are MMDS chapter 4, and two
of them run inside Spark and Delta every day.

## 2. The idea

Trade exactness for a fixed, small state with a known error.

| Question | Structure | Memory | Error |
|---|---|---|---|
| a uniform sample of k items, length unknown | reservoir | k items | none: exactly uniform |
| have I seen x? | Bloom filter | m bits | false positives only |
| how many distinct items? | HyperLogLog | m registers | relative, about 1.04/√m |

## 3. Step by step

### 3.1 Reservoir sampling

Keep the first k items. For the n-th item (n > k), with probability k/n put it in the reservoir,
replacing a uniformly chosen member.

**Claim:** after n items every item is in the reservoir with probability k/n.
**Proof** by induction. True for n = k. Assume it for n - 1. The new item enters with probability
k/n, as required. An older item is in the reservoir with probability k/(n-1), and survives step n
unless the new item enters (k/n) and picks it (1/k), a loss probability of 1/n. So it remains with
probability k/(n-1) · (n-1)/n = k/n. ∎

To sample **users** instead of events (all events of 10% of users), do not flip coins: keep a row if
`hash(user_id) % 10 == 0`. The choice is consistent everywhere without any state.

### 3.2 Bloom filters

An array of m bits and k hash functions. `add` sets k bits; `contains` checks them. A bit that is 0
proves the item was never added.

After n insertions a given bit is still 0 with probability (1 - 1/m)^{kn} ≈ e^{-kn/m}. A new item is
a false positive if its k bits are all set:

```text
p ≈ (1 - e^{-kn/m})^k        minimised at k = (m/n) ln 2, giving p ≈ 0.6185^{m/n}
```

```python run
import math

print("bits/item   best k   false positive rate")
for bits in (4, 8, 10, 16):
    k = max(1, round(bits * math.log(2)))
    p = (1 - math.exp(-k / bits)) ** k
    print(f"{bits:9} {k:8}   {p:.4%}")
```

<!-- result -->
```text
bits/item   best k   false positive rate
        4        3   14.6892%
        8        6   2.1577%
       10        7   0.8194%
       16       11   0.0459%
```
<!-- /result -->

About 10 bits per item give 1% errors, whatever the size of the items. Uses: skip files that cannot
contain a key (Parquet and Delta Bloom filter indexes), drop rows before a join (runtime filters),
cheap "already processed?" checks before an expensive lookup.

### 3.3 HyperLogLog

Hash every item to a uniform bit string. Seeing a hash that starts with r zeros suggests about 2^r
distinct items (**Flajolet–Martin**). One observation is very noisy, so HLL uses the first p bits to
split items into m = 2^p registers, keeps in each the largest "position of the first 1", and combines
the registers with a harmonic mean. Duplicates hash identically, so they change nothing.

Sketches **merge** by taking the maximum per register, so daily sketches give monthly uniques without
rereading events. Exact distinct counts cannot be added.

```python run
from pyspark.sql import functions as F

visits = spark.range(0, 300_000).select(
    (F.col("id") % 3 + 1).alias("day"),
    F.concat(F.lit("u"), (F.col("id") % 3 * 20_000 + F.col("id") % 50_000).cast("string")).alias("user"))

visits.agg(F.count_distinct("user").alias("exact"),
           F.approx_count_distinct("user", 0.02).alias("approx")).show()

daily = visits.groupBy("day").agg(F.hll_sketch_agg("user").alias("sketch"))
daily.select("day", F.hll_sketch_estimate("sketch").alias("users")).orderBy("day").show()
daily.agg(F.hll_sketch_estimate(F.hll_union_agg("sketch")).alias("users_all_days")).show()
```

<!-- result -->
```text
+-----+------+
|exact|approx|
+-----+------+
|90000| 90572|
+-----+------+

+---+-----+
|day|users|
+---+-----+
|  1|49261|
|  2|49510|
|  3|49977|
+---+-----+

+--------------+
|users_all_days|
+--------------+
|         89243|
+--------------+
```
<!-- /result -->

The daily figures add up to more than the total, because users return; the union counts them once.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| summing daily distinct counts | overcounting returning users | merge sketches |
| sampling events when the question is per user | partial sessions, biased rates | sample by hash of the key |
| Bloom filter sized for too few items | false positive rate explodes | size for the expected n |
| `hash()` of Python across processes | different values each run | a fixed hash such as blake2 or `xxhash64` |

## 5. Recap

- Reservoir: exactly uniform in k slots.
- Bloom: no false negatives, ~1% errors at 10 bits per item.
- HLL: a few kilobytes count billions to within a couple of percent, and merge.

## 6. Check yourself

1. Can you remove an item from a Bloom filter?
2. How much more memory halves the HLL error?
3. You need exact counts for billing. Which of these can you use?

<details><summary>Answers</summary>

1. No: its bits may be shared. A counting Bloom filter, with counters instead of bits, can.
2. Four times: the error goes as 1/√m.
3. Only as a pre filter (Bloom). Counts for billing must be exact.
</details>

## 7. Practice

Implement the three in [`exercises/sketches.py`](../exercises/sketches.py). Read MMDS
[chapter 4](http://infolab.stanford.edu/~ullman/mmds/ch4.pdf), including the DGIM algorithm.
