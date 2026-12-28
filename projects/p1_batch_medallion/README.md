# Project 1 · Batch medallion lakehouse (local)

**Level:** basic → intermediate · **After modules:** 01–05, 09 · **Runs:** locally with PySpark + Delta.

## Scenario
The city's mobility team wants daily KPIs per pickup zone (trips, revenue, average duration, tip rate)
from NYC TLC taxi trips. Data lands monthly as Parquet. Analysts need a clean, deduplicated silver
table and a gold table they can trust, and finance asks every number to be reproducible.

## What is already here
A working reference pipeline with the layout used in production repos:
```
pipeline/
  config.py     paths and settings (one place, overridable by env vars)
  bronze.py     raw Parquet -> Delta, adds ingestion metadata, idempotent per source file
  silver.py     typing, cleaning rules, quarantine, dedup, MERGE by trip hash
  gold.py       daily zone KPIs (overwrite only the affected dates with replaceWhere)
  run.py        CLI entrypoint: uv run python -m projects.p1_batch_medallion.pipeline.run --layer all
tests/          unit tests per layer on synthetic data + an end-to-end test
```
Run it on real data:
```bash
uv run python scripts/download_nyc_taxi.py --months 2024-01
uv run python -m projects.p1_batch_medallion.pipeline.run --layer all
uv run pytest projects/p1_batch_medallion -q
```

## Your milestones (this is the project)
1. **Read and explain** every function. Draw the data flow and the grain of each table.
2. **Add the zone dimension:** load `taxi_zone_lookup.csv` into `silver/dim_zone` and enrich gold with
   borough and zone names (broadcast join). Add tests.
3. **Make bronze incremental** with Structured Streaming + checkpoint (module 06) instead of the file
   manifest, and prove reruns are idempotent with a test.
4. **Data quality report:** after each run write a `_quality` Delta table with rule violation counts per
   run (module 09). Fail the run if more than 5% of rows are quarantined.
5. **Performance:** run two months, open the Spark UI, find the most expensive stage, cluster the silver
   table by `pickup_date`, and write down before/after timings in `NOTES.md`.
6. **Port it to Databricks Free Edition:** same code as a Lakeflow pipeline (module 10), data in a volume.
7. **Port it to Fabric:** notebook + pipeline in your trial workspace (module 11).

## Acceptance criteria
- `uv run pytest projects/p1_batch_medallion` green, including your new tests.
- Running the pipeline twice on the same input produces identical silver and gold (row counts and sums).
- Silver has no duplicate `trip_id`; every quarantined row has a reason.
- Gold reconciles with silver: sum of gold revenue per date = sum of silver `total_amount` per date.
- `NOTES.md` explains 3 design decisions and 1 performance finding (this is your interview story).
