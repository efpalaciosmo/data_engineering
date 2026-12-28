# Lesson 2 · Documents, search, Genie and Lakebase

**Time:** 3 h · **You will be able to:** design the pipeline behind a question-answering system, and prepare tables that natural-language tools can use.

---

## 1. Why this matters

In retrieval-augmented generation (RAG) the model answers from passages you give it. Finding the right
passages is a **data pipeline**, which is your job.

## 2. The idea

```text
files ─> parse ─> clean, deduplicate ─> chunk ─> embed ─> index ─> retrieve ─> model answers, citing sources
                  (keep document id, version, permissions on every chunk)
```

On Databricks: `ai_parse_document` reads PDFs and images; **AI Search** (formerly Vector Search) keeps
an index in sync with a Delta table. The source table needs row tracking or change data feed.

## 3. Step by step

### 3.1 Chunking

```python run
def chunks(words, size, overlap):
    step = size - overlap
    return [words[i:i + size] for i in range(0, max(len(words) - overlap, 1), step)]

text = "a refund is paid within ten business days after the returned item reaches our warehouse".split()
for c in chunks(text, size=7, overlap=2):
    print(" ".join(c))
```

<!-- result -->
```text
a refund is paid within ten business
ten business days after the returned item
returned item reaches our warehouse
```
<!-- /result -->

Too small and the answer is split; too large and the passage is mostly noise. Split on headings and
paragraphs where you can, keep the title with each chunk, and test choices on real questions.

### 3.2 Retrieval, in miniature

```python run
import math
from collections import Counter

docs = {"refunds": "refund paid within ten days",
        "shipping": "orders ship in two days",
        "warranty": "warranty covers one year"}

def vec(s):
    return Counter(s.lower().split())

def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    return dot / math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))

for question in ["when is my refund paid", "how long until money comes back"]:
    scores = sorted(((round(cosine(vec(question), vec(d)), 2), name) for name, d in docs.items()), reverse=True)
    print(question, "->", scores[0])
```

<!-- result -->
```text
when is my refund paid -> (0.4, 'refunds')
how long until money comes back -> (0.0, 'warranty')
```
<!-- /result -->

The second question shares no words with the right document: every score is 0 and the
winner is arbitrary. **Embeddings** map text to vectors so
that meaning, not spelling, decides; **hybrid search** combines them with keywords, which still win for
codes and names.

### 3.3 Evaluate retrieval first
For a set of real questions with known source passages, measure **recall@k**: is the right passage in
the first k? If not, no prompt will save the answer.

### 3.4 What a data engineer must guarantee
| Property | How |
|---|---|
| freshness | incremental parsing; sync the index; delete chunks of deleted documents |
| permissions | filter by the user's access at query time |
| no duplicates | hash or MinHash ([module 15](../../15_algorithms_at_scale_mmds/lessons/01_shingling_minhash.md)) |
| traceability | every chunk links to its document and version |

### 3.5 Genie: questions over tables
Genie answers business questions by writing SQL. Its quality is mostly **your modelling**: a clear
gold star schema, table and column comments, primary and foreign keys, **metric views** that define
revenue once, a few example queries and short instructions. Test with a list of questions and known
answers.

### 3.6 Lakebase
Managed Postgres in Databricks for low-latency reads and writes (application state, agent memory,
serving features), with tables synchronised to and from the lakehouse. The distinction to remember:
**Lakebase for transactions and lookups by key, Delta for analytics.**

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| indexing raw PDFs without cleaning | parse, strip headers and footers, deduplicate |
| one shared index for all permissions | filters or separate indexes |
| judging by a few demos | an evaluation set |
| Genie over bronze tables | curated, documented gold |

## 5. Recap
- RAG quality is retrieval quality, which is pipeline quality.
- Natural-language analytics needs good models and definitions.

## 6. Check yourself
1. A document is deleted at the source. What must happen?
2. When does keyword search beat embeddings?

<details><summary>Answers</summary>

1. Its chunks leave the table and the index.
2. Exact identifiers, product codes, names.
</details>

## 7. Practice
The labs in the [module page](../README.md).
