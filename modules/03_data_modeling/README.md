# Module 03 · Data modeling for analytics

> **Goal:** turn operational (OLTP) tables into analytics models people can query correctly and fast:
> dimensional models (Kimball), slowly changing dimensions, the medallion architecture, and when to
> break the rules. Every DP-700/DP-750/Databricks exam has modeling questions, and system-design
> interviews are mostly modeling plus trade-offs.

**Time:** ~8 h · **Engine:** DuckDB (exercise), concepts apply to Delta/Fabric Warehouse.

## 1. Theory

### 1.1 OLTP vs OLAP
| | OLTP (Postgres, SQL Server, app DBs) | OLAP (lakehouse, warehouse) |
|---|---|---|
| workload | many small reads/writes by key | few huge scans + aggregates |
| model | normalized (3NF): no redundancy, safe updates | denormalized (star): fewer joins, easy to query |
| storage | row-oriented | columnar (Parquet/Delta, VertiPaq) |

Normalization recap: 1NF atomic values, 2NF no partial dependency on a composite key, 3NF no
transitive dependency. Analytics deliberately **denormalizes** because joins and readability cost more
than storage.

### 1.2 Dimensional modeling (Kimball) in four decisions
1. **Business process** (orders, payments, shipments).
2. **Grain**: what one fact row means, stated in one sentence ("one row per order line"). Decide it
   *before* choosing columns. Mixed grains in one table = wrong sums.
3. **Dimensions**: the who/what/where/when context (customer, product, store, date).
4. **Facts**: numeric measures at that grain. *Additive* (amount), *semi-additive* (balance: sums
   across customers but not across time), *non-additive* (ratios: store numerator and denominator).

Fact table types: **transaction** (one row per event), **periodic snapshot** (state every day/month),
**accumulating snapshot** (one row per process instance, updated as milestones happen, e.g. order
placed → paid → shipped). **Factless** facts record events with no measure (attendance).

Keys: dimensions get a **surrogate key** (integer, meaningless) besides the **natural/business key**
from the source. Surrogate keys let you keep history (SCD2) and add an **unknown member** (key -1) so
facts with a missing dimension still join and still count.

**Conformed dimensions** are shared by many fact tables (the same `dim_customer` for orders and
support tickets), and the **bus matrix** (processes × dimensions) is how you plan a warehouse.

### 1.3 Slowly changing dimensions (SCD)
| Type | Behaviour | Use when |
|---|---|---|
| 0 | never changes | birth date |
| 1 | overwrite | corrections, attributes whose history nobody needs |
| 2 | new row per change, with `valid_from`, `valid_to`, `is_current` | you must report "as it was" (customer region at order time) |
| 3 | previous value in an extra column | one level of history only |
| 4 / mini-dimension | rapidly changing attributes split out | high-churn attributes |
| 6 | 1+2+3 combined | both "as it was" and "as it is now" |

You implemented the **as-of join** for SCD2 in module 01; you'll build SCD2 with Delta `MERGE` in
module 05 and with Lakeflow `AUTO CDC` in module 10.

### 1.4 Medallion architecture (lakehouse)
- **Bronze**: raw, append-only, source schema + ingestion metadata (`_ingested_at`, `_source_file`). Replayable.
- **Silver**: cleaned, typed, deduplicated, conformed; often 3NF-ish or entity-centric; SCD history here.
- **Gold**: business-level models, usually star schemas or aggregated tables for BI/ML.
It is a *convention*, not a law: what matters is that each layer has a contract (schema, quality, SLA).

### 1.5 Other modeling styles you should be able to discuss
- **One Big Table (OBT)**: pre-joined wide table. Great for a single dashboard, painful to maintain.
- **Data Vault 2.0**: hubs (keys), links (relationships), satellites (history). Auditable, insert-only,
  good for many volatile sources; needs a star on top for BI.
- **Semantic layer**: metrics defined once (Power BI semantic model in Fabric, Unity Catalog metric views
  in Databricks). Star schemas are what these engines are optimized for.

### 1.6 Physical design in the lakehouse (preview of modules 05 and 12)
Partition only very large tables on low-cardinality columns that queries filter on (e.g. date);
prefer **liquid clustering** on Databricks for most tables; keep files 128 MB–1 GB; in Fabric, V-Order
helps Power BI Direct Lake reads.

## 2. Exercises
### 2.1 Build a star schema (graded)
`exercises/build_star.sql` receives the OLTP tables `customers`, `products`, `orders`, `order_lines`
(same as `docker/postgres/init.sql`). Create `dim_customer`, `dim_product`, `dim_date` and
`fact_order_line` exactly as specified in the file header. Run:
```bash
pytest modules/03_data_modeling -q
```
### 2.2 Design (ungraded, write in `exercises/design_notes.md`)
1. A ride-hailing company has processes: trip requested, trip completed, payment, driver rating.
   Write the bus matrix and the grain of each fact table.
2. A bank needs daily account balances. Which fact table type, which additivity, and why can't you
   `SUM(balance)` over a month?
3. Customer `segment` changes monthly and finance wants revenue by the segment *at the time of sale*,
   marketing wants it by the *current* segment. Which SCD type gives both?

## 3. Resources
- Kimball & Ross, *The Data Warehouse Toolkit*, 3rd ed. (chapters 1–3 and 5 are enough to start).
- [Databricks: dimensional modeling with Lakeflow pipelines](https://learn.microsoft.com/azure/databricks/ldp/best-practices/dimensional-modeling)
- [Fabric: dimensional modeling in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/dimensional-modeling-overview)
- Reis & Housley, *Fundamentals of Data Engineering*, ch. 8 (queries, modeling, transformation).

## 4. Certification mapping
DP-750 "design and implement data modeling" (SCD type, granularity, temporal tables, managed vs
external); DP-700 "prepare data for loading into a dimensional model", "denormalize data";
Databricks Pro "Data Modeling (5%)".
