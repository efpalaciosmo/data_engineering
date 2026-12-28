# Data Engineering on Azure: Databricks, Fabric and Spark

An interactive, hands-on course that takes you from "I know some Python, SQL and Azure" to
production-grade data engineering, and maps every topic to four certifications:
**DP-700** (Fabric Data Engineer), **DP-750** (Azure Databricks Data Engineer),
**Databricks Data Engineer Associate** and **Professional**.

Theory is concise and links to the best sources: [Mining of Massive Datasets](http://www.mmds.org/)
for the algorithms and *why*, and the official Microsoft Learn and Databricks documentation for the
platforms. Practice is real: exercises graded by automated tests, and seven projects that look like the
work you will do on the job.

## Read it as a web page
```bash
make setup               # first time (needs podman and uv): builds the container and starts it
make start               # later days; make stop when you finish
                         # course: http://localhost:8000   JupyterLab: http://localhost:8888
```
The site is generated from the Markdown, exercise headers and docstrings in this repository, so edit those
and run `make serve` again. It has the reading path, search (`/`), a focus mode (`f`), previous and next
(`[` `]`), outputs you can hide to predict them first, and exercise pages with the command that grades each one.
What you mark as studied or solved is stored in your browser only.

## How it works
```
modules/NN_topic/
  README.md       theory, resources, certification mapping, self-check
  exercises/      code you write (stubs with precise specs)
  tests/          pytest tests that grade your exercises
  labs/           cloud labs for Databricks Free Edition / Fabric (modules 10, 11)
solutions/NN_topic/   reference solutions (look only after a real attempt)
projects/pN_*/        production-style projects with acceptance criteria
docs/                 setup, study plan, certification maps, interview prep, resources, events
```
With **podman**, everything (Java, Spark, Delta, the CLIs) comes in one container:

```bash
make box                 # a shell inside it, with the repo mounted
```
Or on the host (Delta and real Spark need Java 17 or 21):

```bash
make local               # local environment with uv (PySpark 4, Delta, DuckDB, pytest)
make test-fast           # check your setup in seconds (Krishiv, no Java)
make test-solutions      # full check on real Spark + Delta
make test-module M=01_sql_for_data_engineering   # grade your work on one module
```
Full setup (local, Databricks Free Edition, Fabric trial, Azure with budget alerts): [docs/setup.md](docs/setup.md).
Practice for free: [docs/free-labs.md](docs/free-labs.md) compares the Azure emulators (Azurite, Event Hubs,
Cosmos DB, Azure SQL container), Databricks Free Edition and the Fabric and Azure trials.

## Curriculum
| # | Module | Hands-on | Certs |
|---|---|---|---|
| 00 | [Orientation](modules/00_orientation/) | setup | all |
| 01 | [SQL for data engineering](modules/01_sql_for_data_engineering/) | 9 lessons, cheat sheet, 30 graded exercises easy→hard (DuckDB) | all |
| 02 | [Python for data engineering](modules/02_python_for_data_engineering/) | 5 lessons, 22 graded exercises easy→hard | Pro |
| 03 | [Data modeling](modules/03_data_modeling/) | 4 lessons, 13 graded exercises (DuckDB) | all |
| 04 | [PySpark foundations](modules/04_pyspark_foundations/) · MMDS ch. 2 | 5 lessons, cheat sheet, 24 graded exercises easy→hard | all |
| 05 | [Delta Lake](modules/05_delta_lake/) | 4 lessons, 19 graded functions: MERGE, SCD2, CDF, OPTIMIZE | all |
| 06 | [Ingestion patterns](modules/06_ingestion_patterns/) | 3 lessons; graded: incremental files, watermarks, CDC | all |
| 07 | [Streaming](modules/07_streaming/) · MMDS ch. 4 | 4 lessons; graded: watermarks, joins, foreachBatch, Bloom filter, HyperLogLog | all |
| 08 | [Orchestration](modules/08_orchestration/) | 2 lessons; graded: a mini orchestrator | all |
| 09 | [Data quality and testing](modules/09_data_quality_and_testing/) | 3 lessons; graded: expectations, quarantine, schema contracts | all |
| 10 | [Databricks platform](modules/10_databricks_platform/) | 4 lessons, 5 labs: Unity Catalog, Auto Loader, Lakeflow pipelines, Jobs, system tables | DP-750, Databricks |
| 11 | [Microsoft Fabric](modules/11_microsoft_fabric/) | 6 lessons, 5 labs, KQL and T-SQL exercises | DP-700 |
| 12 | [Performance and cost](modules/12_performance_and_cost/) | 2 lessons; graded: join strategies, skew, salting, file sizing | all |
| 13 | [CI/CD and IaC](modules/13_cicd_and_iac/) | 3 lessons; bundles, GitHub Actions, fabric-cicd, Terraform, Bicep | all |
| 14 | [Governance and security](modules/14_governance_and_security/) | 4 lessons; graded: masking, pseudonymisation, erasure; SQL for Unity Catalog | DP-750, DP-700 |
| 15 | [Algorithms at scale](modules/15_algorithms_at_scale_mmds/) · MMDS ch. 3, 5 | 3 lessons; graded: MinHash, LSH, PageRank | interviews |
| 16 | [AI on the lakehouse](modules/16_ai_on_the_lakehouse/) | 2 lessons, labs: AI functions, AI Search, Genie, Lakebase | DP-750, Pro |
| 17 | [Data Factory](modules/17_data_factory/) | 4 lessons, 5 how-to guides, 9 graded pipelines on a local runner | DP-700, interviews |
| 18 | [Interview problem bank](modules/18_interview_problems/) | 13 classic questions, in SQL and in PySpark | interviews |

## Projects (basic → advanced)
1. [Batch medallion lakehouse](projects/p1_batch_medallion/) – local, working reference pipeline with tests that you extend
2. [Incremental ingestion, CDC and SCD2](projects/p2_incremental_cdc_scd2/) – Postgres → lakehouse
3. [Streaming events](projects/p3_streaming_events/) – Redpanda/Event Hubs → Structured Streaming and Eventstream/KQL
4. [Production lakehouse on Azure Databricks](projects/p4_azure_databricks_lakehouse/) – UC, Lakeflow, bundles, CI/CD, IaC
5. [Microsoft Fabric end to end](projects/p5_fabric_end_to_end/) – lakehouse, warehouse, real-time, deployment pipelines
6. [Capstone: entity resolution at scale](projects/p6_capstone_entity_resolution/) – MinHash-LSH on Spark
7. [Data Factory on Azure, end to end](projects/p7_data_factory_azure/) – three pipelines on your subscription, infrastructure as Bicep

## Certifications
Roadmap and objective-by-objective checklists: [docs/certifications](docs/certifications/README.md).
Suggested order: **DP-700 first** (you use Fabric at work this year), then Databricks Associate, DP-750,
and Databricks Professional. An 8-week plan (4 January to 28 February 2027, three exams) is in [docs/how-to-study.md](docs/how-to-study.md).

## Using AI in this course
Attempt first, without AI, especially SQL and PySpark you will write in interviews. Use AI afterwards
to review, explain errors, or generate test data. Details in [docs/how-to-study.md](docs/how-to-study.md#using-ai-without-losing-interview-readiness).

## Also here
- [Interview prep](docs/interview-prep/README.md): SQL, Spark, Delta, modeling, system design, behavioral
- [Resources](docs/resources.md): MMDS chapter map, Learn paths, books, practice sites
- [Optional events](docs/events.md): free Databricks hands-on training on 13 Jan 2027
- [Progress tracker](progress/PROGRESS.md)

Status: every module from 01 to 18 has study guides; modules 01–09, 12, 14, 15, 17 and 18 have
graded local exercises; modules 10, 11, 13 and 16 are cloud labs; project 1 ships a tested reference
pipeline, project 7 ships infrastructure and reference pipelines, projects 2–6 are specifications with
acceptance criteria for you to build.
