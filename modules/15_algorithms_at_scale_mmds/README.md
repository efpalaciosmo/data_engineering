# Module 15 · Algorithms at scale (Mining of Massive Datasets)

> **Goal:** use the theory of MMDS (Leskovec, Rajaraman, Ullman) as a data engineer: similarity
> search with shingling, MinHash and LSH (entity resolution, dedup), and PageRank as an iterative
> distributed computation. Your variational/optimization background makes these chapters natural:
> MinHash is an unbiased estimator, LSH is a probability amplification argument, PageRank is the
> stationary distribution of a Markov chain found by power iteration.

**Time:** ~14 h · **Runs locally** (pure Python + NumPy; project 6 scales it out with Spark).

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · Shingles, Jaccard, MinHash](lessons/01_shingling_minhash.md) | the estimator, proof and variance | 3 h |
| [2 · Locality-sensitive hashing](lessons/02_lsh.md) | banding, the S-curve, Spark `MinHashLSH` | 3 h |
| [3 · PageRank](lessons/03_pagerank.md) | stationary distribution, dead ends, iteration on Spark | 3 h |

Streams (MMDS ch. 4) are in [module 07 lesson 4](../07_streaming/lessons/04_stream_algorithms.md).

### Chapter map
| MMDS chapter | Where in this course |
|---|---|
| 2 MapReduce and the new software stack, communication cost | module 04 |
| 3 Finding similar items: shingling, MinHash, LSH | **this module**, project 6 |
| 4 Mining data streams | module 07 sketches |
| 5 Link analysis: PageRank, taxation, topic-sensitive | **this module** |
| 6 Frequent itemsets (A-priori, PCY, SON) | optional reading; SON is a MapReduce pattern |
| 7 Clustering (BFR, CURE) | optional; relates to ML feature pipelines |
| 9 Recommendation systems, 11 dimensionality reduction | module 16 context (embeddings) |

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
