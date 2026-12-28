# Project 6 · Capstone: customer entity resolution at scale (MinHash + LSH)

**Level:** advanced · **After modules:** 15, 12 (and everything before) · **Runs:** locally on a sample, then Databricks.

## Scenario
Three systems (CRM, e-commerce, call center) hold customer records with typos, missing fields and
different formats. The business wants one `golden_customer` table with a stable `golden_id`, refreshed
daily, explainable, and cheap enough to run on 50 million records.

## Build
1. **Data generator:** `generate.py` creates N true people and noisy copies across 3 sources (typos,
   swapped names, abbreviations like "Cra"/"Carrera", missing emails), with the ground truth kept aside.
2. **Standardization** in Spark (lowercase, accents removed, address abbreviations, phone formats).
3. **Blocking with LSH:** character shingles → MinHash signatures → banding (your module 15 code as
   pandas UDFs, *and* Spark MLlib `MinHashLSH`); tune bands/rows with the S-curve to hit ≥ 95% recall.
4. **Matching:** score candidate pairs (Jaccard + field rules); threshold; connected components (GraphFrames
   or an iterative label-propagation join) to form clusters; stable `golden_id` across runs.
5. **Survivorship rules** to build the golden record (most recent non-null, source priority).
6. **Evaluation:** precision, recall, F1 against ground truth; pairs compared vs N²/2.
7. **Scale and cost:** run at 1M, 5M, 20M rows; Spark UI analysis; skew in blocks (hot shingles like
   "calle"); cost per run on Databricks; a write-up with a chart of runtime vs N.

## Acceptance criteria
- F1 ≥ 0.9 on the synthetic data, with the trade-off curve documented.
- Candidate pairs grow roughly linearly with N, not quadratically (show the numbers).
- `golden_id` is stable: rerunning without input changes gives identical ids.
- A 2-page technical report you could present in a senior interview.
