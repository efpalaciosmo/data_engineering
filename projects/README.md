# Projects

Seven projects, from a local batch pipeline to a production-style Azure platform. Each one is a
portfolio piece: keep it in this repo (or its own repo), with a README, an architecture diagram,
tests, and a `NOTES.md` with your decisions, trade-offs, failures and numbers. That file is what you
talk through in interviews.

| # | Project | Level | Platform | Modules first |
|---|---|---|---|---|
| 1 | [Batch medallion lakehouse](p1_batch_medallion/) | basic | local PySpark + Delta | 01–05, 09 |
| 2 | [Incremental ingestion, CDC and SCD2](p2_incremental_cdc_scd2/) | intermediate | local Postgres + Spark | 06, 08 |
| 3 | [Streaming events](p3_streaming_events/) | intermediate | local Redpanda → Azure Event Hubs | 07 |
| 4 | [Production lakehouse on Azure Databricks](p4_azure_databricks_lakehouse/) | advanced | Databricks (Free Edition or Azure) | 10, 12–14 |
| 5 | [Microsoft Fabric end to end](p5_fabric_end_to_end/) | advanced | Fabric trial / work sandbox | 11, 13, 14 |
| 6 | [Capstone: entity resolution at scale](p6_capstone_entity_resolution/) | advanced | Spark (local → Databricks) | 15, 12 |
| 7 | [Data Factory on Azure, end to end](p7_data_factory_azure/) (three projects) | intermediate → advanced | your Azure subscription | 17 |

**Rules for every project**
- Idempotent reruns, tests in CI, no secrets in git, a cost note, and a "what I would do next" section.
- Use AI the way the course says: you design and write first; AI may review, explain errors or generate fake data.
- Projects 4 and 5 can incur cost on Azure. Start with Free Edition / the Fabric trial; on Azure create a budget alert first.
