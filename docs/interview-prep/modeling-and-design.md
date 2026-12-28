# Data modeling and system design

1. **Facts vs dimensions; what is grain?**
<details><summary>Answer</summary>
Facts are measurements of events (numeric, additive); dimensions give context (who, what, where, when). Grain = what one fact row represents; declare it before choosing columns. Mixing grains causes double counting.
</details>

2. **Why surrogate keys?**
<details><summary>Answer</summary>
Stable across source system changes, support SCD2 (many versions of one natural key), allow unknown members (-1) for late or missing dimensions, and keep joins narrow.
</details>

3. **Idempotent pipeline: definition and how?**
<details><summary>Answer</summary>
Running it again with the same input produces the same output. Techniques: MERGE by key, overwrite a deterministic partition (replaceWhere), deterministic ids (hashes), checkpoints for processed inputs, parameterizing by logical date instead of now().
</details>

4. **Late-arriving dimension?**
<details><summary>Answer</summary>
The fact references a customer not yet in the dimension. Insert an inferred/placeholder member (or use -1) and update it when the dimension record arrives; or hold the fact in a waiting table. Choose by business tolerance for temporary "unknown".
</details>

## System design prompts (practice 30 minutes each, draw it)
1. **Daily sales reporting from 40 store databases into Power BI** (on-prem SQL Servers). Consider: gateway,
   incremental extraction vs CDC, Fabric mirroring/Copy job vs ADF, bronze/silver/gold, SCD2 products,
   RLS per region, failure handling, cost.
2. **Real-time fraud signals from card transactions** (5k events/s). Event Hubs, Structured Streaming
   vs Eventstream/Eventhouse, stateful features with watermarks, serving to an API (Lakebase), exactly-once,
   replay, monitoring lag.
3. **Customer 360 across CRM, web and call center** (project 6): entity resolution with LSH, golden
   record, PII governance, GDPR erasure.
4. **Migrate a nightly 6-hour ETL in stored procedures to the lakehouse.** Strategy: inventory, parallel
   run, reconciliation, incremental redesign, cut-over, decommission.

For each: requirements (latency, volume, consumers), sources, ingestion, storage/model, processing,
serving, governance/security, orchestration, observability, cost, failure modes, and what you would do in v2.
