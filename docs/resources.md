# Resources

## Your two main sources
### Mining of Massive Datasets (Leskovec, Rajaraman, Ullman) — http://www.mmds.org/
Free book, slides and videos. How it maps to this course:
| Chapter | Topic | Module |
|---|---|---|
| 1 | Data mining, hashing, power laws | 00, 15 |
| 2 | MapReduce, distributed file systems, communication cost | 04 |
| 3 | Finding similar items: shingling, MinHash, LSH | 15, P6 |
| 4 | Mining data streams: sampling, Bloom filters, counting distinct, DGIM | 07 |
| 5 | Link analysis: PageRank, taxation, link spam | 15 |
| 6 | Frequent itemsets: A-priori, PCY, SON | optional (15) |
| 7 | Clustering: BFR, CURE | optional |
| 9 | Recommendation systems | 16 context |
| 10 | Mining social-network graphs | optional (P6 connected components) |
| 11 | Dimensionality reduction (SVD, CUR) | optional, 16 context |

### Microsoft Learn (official, free)
- **DP-700T00** Microsoft Fabric Data Engineer: learning paths on ingestion, lakehouse, Real-Time
  Intelligence, warehouse, and managing Fabric. Exam practice assessment on the certification page.
- **DP-750T00** Azure Databricks Data Engineer: learning paths for environment setup, Unity Catalog,
  data processing with Lakeflow, deployment and monitoring.
- Free Learn sandboxes give temporary Azure resources for many units.
- Applied skills (free, short, hands-on): look for Fabric lakehouse, Fabric data warehouse and Fabric
  Real-Time Intelligence credentials on Microsoft Learn.

## Databricks
- Databricks Academy (free self-paced): *Data Engineering with Databricks*, *Get Started with Databricks for Data Engineering*, *Advanced Data Engineering with Databricks*
- [Azure Databricks documentation](https://learn.microsoft.com/azure/databricks/) · [Delta Lake docs](https://docs.delta.io/)
- [Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition)

## Books (in priority order)
1. *Fundamentals of Data Engineering* — Joe Reis, Matt Housley (O'Reilly, 2022): the lifecycle and vocabulary.
2. *Designing Data-Intensive Applications* — Martin Kleppmann (2nd ed. in progress; 1st ed. 2017): the systems theory behind everything (replication, partitioning, transactions, streams). Best long-term investment for interviews.
3. *Learning Spark*, 2nd ed. — Damji et al. (free PDF from Databricks).
4. *Delta Lake: The Definitive Guide* — Haines, Lee, Das, Wenig (O'Reilly, 2024).
5. *The Data Warehouse Toolkit*, 3rd ed. — Kimball & Ross: dimensional modeling.
6. *Spark: The Definitive Guide* — Chambers & Zaharia (older, still good for internals).

## Free courses and practice
- [DataTalksClub Data Engineering Zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) (free cohort-based course; good second opinion on projects)
- SQL practice: [LeetCode database problems](https://leetcode.com/problemset/database/), [DataLemur](https://datalemur.com/), [StrataScratch](https://www.stratascratch.com/), [Advent of SQL](https://adventofsql.com/)
- PySpark practice: re-solve the SQL problems in the DataFrame API.
- [Spark documentation](https://spark.apache.org/docs/latest/) (SQL guide, Structured Streaming guide, tuning)

## Community
- Databricks Community forums and user groups; Microsoft Fabric Community; local meetups (Bogotá/Medellín data groups).
- Follow the release notes: [Databricks](https://learn.microsoft.com/azure/databricks/release-notes/) and [Fabric](https://learn.microsoft.com/fabric/fundamentals/whats-new). Product names change often (e.g., DLT → Lakeflow Spark Declarative Pipelines, Asset Bundles → Declarative Automation Bundles), and exams follow.
