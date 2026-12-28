# Module 03 · Data modeling for analytics

> **Goal:** turn operational (OLTP) tables into analytics models people can query correctly and fast:
> dimensional models (Kimball), slowly changing dimensions, the medallion architecture, and when to
> break the rules. Every DP-700/DP-750/Databricks exam has modeling questions, and system-design
> interviews are mostly modeling plus trade-offs.

**Time:** about 10 h (week 3 of the 8-week plan) · **Engine:** DuckDB; the ideas apply to Delta and Fabric Warehouse.

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [Grain, facts and dimensions](lessons/01_grain_facts_dimensions.md) | 2 h | say the grain, normalize, avoid fan-out |
| 2 | [Building a star schema](lessons/02_building_a_star.md) | 2 h | surrogate keys, date dimension, fact types, additivity, bridges |
| 3 | [History and SCD](lessons/03_history_scd.md) | 2 h | SCD types, type 2, point-in-time joins, late data |
| 4 | [Lakehouse modeling and the design interview](lessons/04_lakehouse_and_design_interview.md) | 2 h | medallion, wide tables, Data Vault, answering a design question |

## Exercises (13, graded by tests)

| Level | Exercises | Lessons |
|---|---|---|
| **Easy** (4) | `e01_grain_check` · `e02_dim_product` · `e03_dim_date` · `e04_additivity` | 1–2 |
| **Medium** (4) | `m01_fact_sales` · `m02_star_query` · `m03_periodic_snapshot` · `m04_accumulating_snapshot` | 2 |
| **Hard** (5) | `h01_scd_types` · `h02_point_in_time_fact` · `h03_late_arriving` · `h04_payment_bridge` · [`exercises/build_star.sql`](exercises/build_star.sql), a full star schema | 3–4 |

```bash
uv run pytest modules/03_data_modeling          # everything
uv run pytest modules/03_data_modeling -k m03   # one exercise
```

**Design practice** (not graded, write in [`exercises/design_notes.md`](exercises/design_notes.md)):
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
