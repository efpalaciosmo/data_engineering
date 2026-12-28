# Project 2 · Incremental ingestion, CDC and SCD Type 2

**Level:** intermediate · **After modules:** 05, 06, 08, 09 · **Runs:** locally (`make up` starts Postgres with the `shop` schema from `docker/postgres/init.sql`).

## Scenario
An e-commerce OLTP database (customers, products, orders, order_lines) must feed the lakehouse every
15 minutes. Customers change city and segment over time and marketing needs history (SCD2).
Orders can be updated (status) and occasionally deleted.

## Build
1. **Simulator:** `simulate.py` inserts/updates/deletes rows in Postgres at a configurable rate (use `psycopg`).
2. **Two ingestion paths, compare them:**
   a. *High watermark* on `updated_at` for orders (module 06 exercise 2, with an overlap window);
   b. *CDC*: logical replication with Debezium (add a `debezium/connect` container writing to Redpanda) or
      the `wal2json` plugin. Land change events in bronze as JSON.
3. **Silver:** apply CDC to `orders` with deletes and ordering (module 06 `apply_cdc`), SCD2 `dim_customer`
   (module 05 `scd2_merge`), SCD1 `dim_product`.
4. **Gold:** `fact_order_line` with surrogate keys looked up **as of the order time** from SCD2
   (point-in-time join), daily sales by segment.
5. **Orchestration:** a DAG (Airflow in Docker *or* your module 08 orchestrator) with retries, a backfill
   command for a date range, and a quality gate.
6. **Reconciliation job:** counts and sums per day, source vs silver, written to a `_reconciliation` table.

## Acceptance criteria
- A customer that moved twice has 3 rows in `dim_customer`, exactly one current, no overlapping validity.
- A deleted order disappears from silver within one run; replaying the same CDC batch changes nothing.
- Facts join to the customer version valid at order time (test with a crafted example).
- Kill the job mid-run, restart: no duplicates, no gaps (write the experiment up in NOTES.md).
- Watermark vs CDC write-up: which misses deletes, latency, load on source, ops cost.

## Interview angle
"How do you handle late-arriving dimensions?" (unknown member −1 then update, or hold facts), "What
if CDC events arrive out of order?" (sequence numbers), "How do you backfill without double counting?"
