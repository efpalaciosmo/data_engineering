# Module 16 · AI on the lakehouse (for data engineers)

> **Goal:** know the AI features a data engineer is now expected to build *pipelines for*:
> AI functions in SQL, Genie / Genie One, vector search for RAG, Lakebase for app state, and Copilot
> and AI functions in Fabric. You asked to keep AI usage modest so you stay interview-ready, so this
> module is about using AI *inside data pipelines*, not about letting it write your code.

**Time:** ~8 h · **Runs on:** Free Edition (some features are limited or unavailable there; Fabric trial excludes Copilot).

## 1. Theory
- **AI functions** (Databricks SQL): `ai_query(endpoint, prompt)`, `ai_classify`, `ai_extract`,
  `ai_parse_document`, `ai_summarize`, `ai_translate`, `ai_mask`. Batch them in pipelines like any
  transformation; watch cost, determinism (store model + prompt version), and evaluation.
  Fabric has AI functions in notebooks (pandas/PySpark) on paid capacities.
- **Unstructured data pipelines:** PDFs → `ai_parse_document` → chunking → embeddings → **Vector
  Search** index synced from a Delta table (CDF must be on). The data engineering work is the sync,
  freshness, dedup (module 15 MinHash!), access control and quality, not the model.
- **Genie / Genie One:** natural-language analytics over curated gold tables. Quality depends on your
  modeling, comments, certified metrics (metric views) and instructions. DP-750 lists configuring
  Genie One instructions.
- **Lakebase:** managed Postgres in Databricks for low-latency app state (e.g., agent memory, feature
  serving), synced with Delta tables. The 13 Jan 2027 World Tour hands-on training covers it.
- **Copilot in Fabric** (paid capacities): notebook, Data Factory and SQL Copilot; Fabric data agents.
- **Your rule for AI as a coding assistant in this course:** attempt first without AI; then use it to
  review, explain an error, or generate test data. Never paste company data or secrets into a public AI tool.

## 2. Labs
1. In Databricks SQL, run `ai_classify` over 50 synthetic support tickets into 4 categories, save to a
   table with the model name and a `prompt_version` column. Compute agreement with hand labels.
2. Build a small RAG source table: chunk 3 public documents (e.g., Delta Lake docs pages you saved),
   enable CDF, create a Vector Search index (if available in your workspace), and write a query.
3. Create a metric view or well-commented gold table, attach it to a Genie space, and write 5 instructions
   that fix the mistakes you observe.
4. Write a one-page design note: how you would monitor cost and quality of an `ai_query` step in a
   nightly pipeline (sampling, eval set, alerting on drift, caching identical inputs).

## 3. Resources
- [AI functions](https://learn.microsoft.com/azure/databricks/large-language-models/ai-functions) · [Vector Search](https://learn.microsoft.com/azure/databricks/vector-search/vector-search) · [Lakebase](https://learn.microsoft.com/azure/databricks/oltp/)
- [Genie](https://learn.microsoft.com/azure/databricks/genie/) · [Metric views](https://learn.microsoft.com/azure/databricks/metric-views/)
- [Fabric AI functions](https://learn.microsoft.com/fabric/data-science/ai-functions/overview) · [Copilot in Fabric](https://learn.microsoft.com/fabric/fundamentals/copilot-fabric-overview)
- Optional event: see [docs/events.md](../../docs/events.md) (free Databricks hands-on training, 13 Jan 2027).

## 4. Certification mapping
DP-750: Genie One instructions. Databricks Pro §3 (`ai_query` in data manipulation).
