# Module 15 · Algorithms at scale (Mining of Massive Datasets)

> **Goal:** use the theory of MMDS (Leskovec, Rajaraman, Ullman) as a data engineer: similarity
> search with shingling, MinHash and LSH (entity resolution, dedup), and PageRank as an iterative
> distributed computation. Your variational/optimization background makes these chapters natural:
> MinHash is an unbiased estimator, LSH is a probability amplification argument, PageRank is the
> stationary distribution of a Markov chain found by power iteration.

**Time:** ~14 h · **Runs locally** (pure Python + NumPy; project 6 scales it out with Spark).

## 1. Theory and the chapter map
| MMDS chapter | Where in this course |
|---|---|
| 2 MapReduce and the new software stack, communication cost | module 04 |
| 3 Finding similar items: shingling, MinHash, LSH | **this module**, project 6 |
| 4 Mining data streams | module 07 sketches |
| 5 Link analysis: PageRank, taxation, topic-sensitive | **this module** |
| 6 Frequent itemsets (A-priori, PCY, SON) | optional reading; SON is a MapReduce pattern |
| 7 Clustering (BFR, CURE) | optional; relates to ML feature pipelines |
| 9 Recommendation systems, 11 dimensionality reduction | module 16 context (embeddings) |

### 1.1 Shingling, Jaccard and MinHash
Represent a document (or a customer record) as a set of *k*-shingles. Jaccard similarity
J(A, B) = |A ∩ B| / |A ∪ B|. For a random permutation π, P[min π(A) = min π(B)] = J(A, B), so a
signature of *n* min-hashes estimates J with variance J(1−J)/n. In practice use *n* hash functions
h_i(x) = (a_i·x + b_i) mod p instead of permutations.

### 1.2 Locality-sensitive hashing (banding)
Split the *n*-row signature into *b* bands of *r* rows. Two items become a **candidate pair** if
they agree on all rows of at least one band. P(candidate | similarity s) = 1 − (1 − s^r)^b, an
S-curve with threshold ≈ (1/b)^(1/r). Pick b, r to trade false positives (extra comparisons) against
false negatives (missed matches). This is how you avoid O(N²) comparisons in entity resolution.

### 1.3 PageRank
With column-stochastic transition matrix M, r = β·M·r + (1−β)·e/N (taxation, β≈0.85) handles spider
traps; dead ends (columns of zeros) leak mass, so redistribute it (or remove dead ends recursively).
Power iteration converges geometrically at rate β. In Spark it is an iterative join of the rank
vector with the edge list: a good example of why caching and partitioning matter (module 12).

## 2. Exercises (`exercises/similarity.py`, `exercises/pagerank.py`)
1. `shingles(text, k)`, `jaccard(a, b)`
2. `minhash_signature(items, num_hashes, seed)` and `estimate_jaccard(sig1, sig2)`
3. `lsh_candidates(signatures, bands, rows)` → set of candidate pairs
4. `candidate_probability(s, bands, rows)`
5. `pagerank(edges, n, beta, tol)` handling dead ends, checked against NumPy.

## 3. Resources
- [MMDS book, slides and videos](http://www.mmds.org/) (ch. 3 and 5)
- [Spark MLlib MinHashLSH](https://spark.apache.org/docs/latest/ml-features.html#minhash-for-jaccard-distance)
- Broder (1997), *On the resemblance and containment of documents*.

## 4. Why this matters for the job
Entity resolution (dedup customers across CRMs), near-duplicate detection in ingestion, approximate
nearest neighbour search behind vector indexes (module 16), and graph metrics. Few candidates can
explain the math; being able to is a differentiator in senior interviews.
