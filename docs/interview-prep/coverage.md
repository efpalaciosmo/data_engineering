# What interviews ask, and where the course covers it

The list follows the topics that public interview question collections for Azure data engineers repeat in
2026 and the skills of the four exams. It is not a survey of companies: check it against the job posts
you apply to.

**Status:** *graded* = lessons and exercises with tests · *lessons* = study guide, practice on the
platform.

| Topic | Asked as | Where | Status |
|---|---|---|---|
| SQL joins, aggregation, NULLs | live coding | [module 01](../../modules/01_sql_for_data_engineering/) | graded |
| window functions, top N, dedup, streaks, sessions | live coding | 01, [module 18](../../modules/18_interview_problems/) | graded |
| PySpark DataFrame, joins, windows, nested JSON, UDFs | live coding | [04](../../modules/04_pyspark_foundations/), 18 | graded |
| Spark internals: shuffle, partitions, AQE, skew, caching | theory and debugging | [12](../../modules/12_performance_and_cost/) | graded |
| Delta: log, MERGE, SCD2, CDF, OPTIMIZE, VACUUM, clustering | theory and coding | [05](../../modules/05_delta_lake/) | graded |
| data modeling: grain, star, SCD, medallion | design round | [03](../../modules/03_data_modeling/) | graded |
| Data Factory: metadata-driven, incremental, errors, triggers | scenarios | [17](../../modules/17_data_factory/) | graded (local runner) |
| Databricks: compute, Unity Catalog, Auto Loader, pipelines, jobs | platform round | [10](../../modules/10_databricks_platform/) | lessons |
| Python for data engineering, testing | coding | [02](../../modules/02_python_for_data_engineering/) | graded |
| ingestion patterns, CDC | design round | [06](../../modules/06_ingestion_patterns/), 17 | graded |
| Structured Streaming, watermarks | theory | [07](../../modules/07_streaming/) | graded |
| orchestration | scenarios | [08](../../modules/08_orchestration/), 17 | graded |
| data quality and testing | scenarios | [09](../../modules/09_data_quality_and_testing/) | graded |
| Microsoft Fabric | platform round, DP-700 | [11](../../modules/11_microsoft_fabric/) | lessons |
| CI/CD and infrastructure as code | senior round | [13](../../modules/13_cicd_and_iac/) | lessons |
| governance and security | senior round, DP-750 | [14](../../modules/14_governance_and_security/), 10 | graded |

## Order of attack before an interview
1. SQL patterns (module 18, lesson 1) until each takes under 15 minutes.
2. The same questions in PySpark.
3. Spark performance and Delta MERGE out loud.
4. One design question (module 03, lesson 4) and one pipeline scenario (module 17).
5. The platform questions for the company's stack: [Data Factory](data-factory.md), [Databricks](databricks.md).
