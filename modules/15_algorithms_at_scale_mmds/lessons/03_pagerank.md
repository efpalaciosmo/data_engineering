# Lesson 3 · PageRank and iteration at scale

**Time:** 3 h · **You will be able to:** derive PageRank as a stationary distribution, handle dead ends and traps, and run iterations efficiently on a cluster. MMDS ch. 5.

---

## 1. Why this matters

It is the standard example of an **iterative** distributed algorithm, which is where shuffles,
caching and skew stop being theory.

## 2. The idea

A surfer follows a random link with probability β and jumps to a random page otherwise. PageRank is
the long-run fraction of time on each page:

**r = β·M·r + (1 − β)·e/N**,  where M_ij = 1/outdeg(j) if j links to i.

With β < 1 the matrix β·M + (1−β)·E/N (all entries of E equal 1) is positive and column stochastic,
so by Perron–Frobenius there is exactly one stationary distribution, and power iteration converges to
it from any start. The second eigenvalue has modulus at most β, hence the error falls roughly as β^k.

| Trouble | What happens without care |
|---|---|
| **dead end** (no outgoing links) | M is not stochastic: probability leaks and ranks fade to zero |
| **spider trap** (a group with no way out) | it absorbs all the rank |

The jump (**taxation**) fixes traps. For dead ends, give their mass back to all pages (equivalently,
make them link everywhere), or remove them recursively and compute them afterwards.

## 3. Step by step

### 3.1 See both problems with linear algebra

```python run
import numpy as np
# A -> B, C    B -> A    C -> D    D -> C      (C and D are a trap)
M = np.array([[0.0, 1.0, 0.0, 0.0],
              [0.5, 0.0, 0.0, 0.0],
              [0.5, 0.0, 0.0, 1.0],
              [0.0, 0.0, 1.0, 0.0]])
for beta in (1.0, 0.8):
    G = beta * M + (1 - beta) / 4
    values, vectors = np.linalg.eig(G)
    r = np.real(vectors[:, np.argmax(np.real(values))])
    second = sorted(np.abs(values))[-2]
    print(f"beta={beta}: rank={np.round(r / r.sum(), 3) + 0.0}  |second eigenvalue|={second:.3f}")
```

<!-- result -->
```text
beta=1.0: rank=[0.  0.  0.5 0.5]  |second eigenvalue|=1.000
beta=0.8: rank=[0.132 0.103 0.397 0.368]  |second eigenvalue|=0.800
```
<!-- /result -->

Without taxation the trap takes everything, and because it is periodic (|λ₂| = 1) power iteration would
not even settle. With β = 0.8, A and B keep some rank and |λ₂| = β.

For N = 10⁹ pages no one forms G or calls an eigensolver: the matrix is sparse, so you iterate over
the **edges**, and add the jump term as a constant.

### 3.2 One iteration in Spark
```python
contributions = (edges.join(ranks, edges.src == ranks.node)
                      .select("dst", (F.col("rank") / F.col("outdeg")).alias("c")))
# then: sum per dst, keep nodes with no incoming links, apply beta, share the lost mass
```
| Cost | Remedy |
|---|---|
| the edge table is re-read each iteration | cache it |
| a join shuffle each iteration | partition edges and ranks by the same key, once |
| lineage grows every iteration | checkpoint every few iterations |
| pages with millions of links | adaptive skew handling, or salting |

This is MapReduce matrix–vector multiplication (MMDS §2.3 and §5.2); **communication cost**, not CPU,
is what you minimise.

### 3.3 Variants
| Variant | Change | Use |
|---|---|---|
| topic-sensitive / personalised | jump only to a chosen set of pages | recommendations |
| TrustRank | jump to trusted pages | spam detection |
| HITS | two scores, hubs and authorities | citation-like graphs |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| ignoring dead ends | check that ranks sum to 1 every iteration |
| dropping nodes with no incoming links in the join | left join from the node list |
| a fixed number of iterations without a check | stop on the change in L1 norm |
| `collect()` of the ranks inside the loop | keep them distributed |

## 5. Recap
- PageRank is the stationary distribution of a taxed random walk; power iteration, rate β.
- Sparse edge joins; cache, co-partition, checkpoint.

## 6. Check yourself
1. About how many iterations for an error of 10⁻⁶ with β = 0.85?
2. Why does the sum of ranks drop with dead ends?
3. How does personalised PageRank differ?

<details><summary>Answers</summary>

1. 0.85^k ≤ 10⁻⁶ gives k ≥ 85.
2. Their columns are zero: mass that arrives is not passed on.
3. The jump distribution is concentrated on chosen nodes.
</details>

## 7. Practice
[`pagerank.py`](../exercises/pagerank.py): from an edge list, with dead ends, checked against NumPy.
