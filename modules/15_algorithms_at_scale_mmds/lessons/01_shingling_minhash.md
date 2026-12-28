# Lesson 1 · Similarity: shingles, Jaccard and MinHash

**Time:** 3 h · **You will be able to:** turn records into sets, and estimate their similarity from small signatures with known error. MMDS §3.1–3.3.

---

## 1. Why this matters

The same customer is "Ana Gómez, Cra 7 #12-30" in one system and "ANA GOMEZ, Carrera 7 12 30" in
another. Finding near-duplicates among millions of records is **entity resolution**, and comparing
all pairs is impossible: 10⁷ records make 5·10¹³ pairs.

## 2. The idea

1. Represent a record as the set of its **k-shingles** (substrings of length k). "ana" with k = 2 is
   {an, na}.
2. Measure similarity by **Jaccard**: J(A, B) = |A ∩ B| / |A ∪ B|.
3. Replace each large set with a short **signature** that preserves J in expectation.

| Choice of k | Effect |
|---|---|
| too small (1, 2) | everything looks similar |
| too large | one typo destroys many shingles |
| usual | 2–5 characters for names and addresses, 5–10 for documents, or words |

Normalise first (case, accents, punctuation, abbreviations): it often matters more than the algorithm.

## 3. Step by step

### 3.1 The key lemma
Let π be a uniformly random permutation of the universe and h(A) = min π(A). Then

**P[h(A) = h(B)] = J(A, B).**

*Proof.* Consider the element x of A ∪ B with the smallest π(x). Each element of A ∪ B is equally
likely to be that one. h(A) = h(B) exactly when x lies in A ∩ B: if x were only in A, then h(B) would
be larger than π(x) = h(A). So the probability is |A ∩ B| / |A ∪ B|. ∎

### 3.2 Watch the estimator work
With n independent permutations, the fraction of agreeing positions estimates J. Each position is a
Bernoulli(J) variable, so the estimate is unbiased with variance J(1−J)/n.

```python run
import random, statistics
universe = list(range(300))
A, B = set(range(0, 180)), set(range(90, 270))
true_j = len(A & B) / len(A | B)
rng = random.Random(0)

def estimate(n):
    agree = 0
    for _ in range(n):
        order = universe[:]
        rng.shuffle(order)                        # a random permutation
        rank = {x: i for i, x in enumerate(order)}
        agree += min(A, key=rank.get) == min(B, key=rank.get)
    return agree / n

print("true J:", round(true_j, 3))
for n in (25, 100, 400):
    values = [estimate(n) for _ in range(200)]
    predicted = (true_j * (1 - true_j) / n) ** 0.5
    print(f"n={n:4d}  mean={statistics.mean(values):.3f}  sd={statistics.stdev(values):.3f}  theory={predicted:.3f}")
```

<!-- result -->
```text
true J: 0.333
n=  25  mean=0.339  sd=0.092  theory=0.094
n= 100  mean=0.326  sd=0.042  theory=0.047
n= 400  mean=0.334  sd=0.023  theory=0.024
```
<!-- /result -->

The error falls as 1/√n: four times the signature, half the error.

### 3.3 From permutations to hash functions
Storing and applying random permutations of a huge universe is too expensive. Use hash functions
h(x) = (a·x + b) mod p with p a large prime and random a ≠ 0, b, applied to a hash of each shingle.
Keep, for each function, the **minimum** over the set. One pass over the data, n numbers per record,
and the signature of a union is the elementwise minimum, so it distributes perfectly:

```text
map:    (record, shingle) -> (record, [h1(x), h2(x), ...])
reduce: elementwise min per record
```

Use a stable hash for shingles: Python's `hash()` of a string changes between processes.

### 3.4 Other similarities
| Measure | Sketch | Use |
|---|---|---|
| Jaccard | MinHash | sets, shingles |
| cosine | random hyperplanes (SimHash) | embeddings, tf-idf |
| Euclidean | random projections into buckets | numeric vectors |
| edit distance | none as simple | verify candidates with it |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| `hash()` across workers | a seeded, stable hash |
| signatures from different hash functions compared | fix the seed, store it |
| shingling before normalising | normalise first |
| trusting the estimate near the threshold | verify candidates with exact similarity |

## 5. Recap
- Records as sets; min-hash agreement probability equals Jaccard; n hashes give error ~ 1/√n.
- Signatures are mergeable, hence cheap to compute in a distributed way.

## 6. Check yourself
1. How many hash functions for a standard deviation of at most 0.025, whatever J is?
2. Why is the signature of A ∪ B the elementwise minimum?
3. What does MinHash say about two empty sets?

<details><summary>Answers</summary>

1. The variance is largest at J = ½: 0.25/n ≤ 0.025² gives n ≥ 400.
2. min over a union is the min of the minima.
3. Nothing: J is 0/0. Filter empty records.
</details>

## 7. Practice
`shingles`, `jaccard`, `minhash_signature`, `estimate_jaccard` in
[`similarity.py`](../exercises/similarity.py).
