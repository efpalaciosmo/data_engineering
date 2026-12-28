# Lesson 2 · Locality-sensitive hashing

<!-- delta -->

**Time:** 3 h · **You will be able to:** find candidate pairs without comparing all pairs, and tune bands and rows for a similarity threshold. MMDS §3.4–3.7.

---

## 1. Why this matters

Signatures make one comparison cheap. There are still too many pairs. LSH compares only records that
collide in some bucket.

## 2. The idea

Split a signature of n = b·r values into **b bands of r rows**. Hash each band to a bucket. Two records
are **candidates** if they share a bucket in at least one band.

For a pair with similarity s: a band matches with probability s^r; no band matches with probability
(1 − s^r)^b. So

**P(candidate) = 1 − (1 − s^r)^b**

an S-shaped curve with its steep part near s ≈ (1/b)^(1/r).

| b, r | threshold | s=0.2 | s=0.4 | s=0.6 | s=0.8 | s=0.9 |
|---|---|---|---|---|---|---|
| 50, 2 | 0.14 | 0.870 | 1.000 | 1.000 | 1.000 | 1.000 |
| 20, 5 | 0.55 | 0.006 | 0.186 | 0.802 | 1.000 | 1.000 |
| 10, 10 | 0.79 | 0.000 | 0.001 | 0.059 | 0.679 | 0.986 |

All three use at most 100 hashes. More bands: fewer missed matches, more useless comparisons.

## 3. Step by step

### 3.1 AND and OR
Requiring all r rows is an **AND**: it pushes probabilities down, and small ones much faster. Accepting
any of b bands is an **OR**: it pushes them up. Composing them turns a weak family (probability s) into
a sharp classifier. The same amplification works for any locality-sensitive family.

### 3.2 A family for cosine similarity
Take a random vector w and keep the sign of w·x. Two vectors with angle θ get the same sign with
probability 1 − θ/π (the hyperplane must miss the arc between them).

```python run
import numpy as np
rng = np.random.default_rng(0)
x = np.array([1.0, 0.0])
for degrees in (10, 45, 90):
    t = np.radians(degrees)
    y = np.array([np.cos(t), np.sin(t)])
    w = rng.normal(size=(100_000, 2))
    same = np.mean((w @ x > 0) == (w @ y > 0))
    print(f"{degrees:3d} degrees: simulated {same:.3f}, theory {1 - degrees / 180:.3f}")
```

<!-- result -->
```text
 10 degrees: simulated 0.944, theory 0.944
 45 degrees: simulated 0.750, theory 0.750
 90 degrees: simulated 0.499, theory 0.500
```
<!-- /result -->

This is the idea behind approximate nearest neighbour search over embeddings.

### 3.3 In Spark
Spark MLlib ships MinHash over sparse binary vectors. It uses OR-amplification (one row per table) and
then filters by the exact Jaccard **distance**, 1 − J.

```python run
from pyspark.ml.feature import MinHashLSH
from pyspark.ml.linalg import Vectors

records = spark.createDataFrame([
    (1, Vectors.sparse(10, [0, 1, 2, 3], [1.0] * 4)),
    (2, Vectors.sparse(10, [0, 1, 2, 4], [1.0] * 4)),
    (3, Vectors.sparse(10, [6, 7, 8, 9], [1.0] * 4))], ["id", "features"])
model = MinHashLSH(inputCol="features", outputCol="hashes", numHashTables=8, seed=7).fit(records)
pairs = model.approxSimilarityJoin(records, records, 0.5, distCol="distance")
pairs.where("datasetA.id < datasetB.id").selectExpr(
    "datasetA.id AS a", "datasetB.id AS b", "round(distance, 3) AS distance").show()
```

<!-- result -->
```text
+---+---+--------+
|  a|  b|distance|
+---+---+--------+
|  1|  2|     0.4|
+---+---+--------+
```
<!-- /result -->

Records 1 and 2 share 3 of 5 elements: distance 0.4.

### 3.4 The full pipeline
```text
normalise ─> shingle ─> signature ─> band buckets ─> candidate pairs ─> exact score ─> cluster matches
```
Clustering matched pairs is a **connected components** problem. And watch for **skew**: a value shared
by a huge number of records (an empty address) creates a bucket with quadratically many pairs.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| treating candidates as matches | verify exactly |
| choosing b, r by habit | start from the similarity you must catch and the recall you need |
| ignoring giant buckets | cap them, drop uninformative values |
| no labelled sample | measure precision and recall on pairs you checked by hand |

## 5. Recap
- Bands and rows turn similarity into a sharp yes/no collision test.
- Threshold ≈ (1/b)^(1/r); always verify candidates.

## 6. Check yourself
1. With b = 20, r = 5, what fraction of pairs at s = 0.8 is missed?
2. You miss too many true matches. Increase b or r?
3. Why is transitive closure of matches risky?

<details><summary>Answers</summary>

1. (1 − 0.8⁵)²⁰ ≈ 0.0004.
2. b (or decrease r).
3. A~B and B~C does not imply A~C; chains can merge unrelated records into one cluster.
</details>

## 7. Practice
`lsh_candidates` and `candidate_probability` in [`similarity.py`](../exercises/similarity.py), then
[project 6](../../../projects/p6_capstone_entity_resolution/README.md).
