# Module 09 · Data quality, testing and observability

> **Goal:** make pipelines trustworthy: unit tests for transformations, data contracts and
> expectations at layer boundaries, quarantine instead of silent drops, and monitoring that tells you
> about a problem before a stakeholder does.

**Time:** ~8 h · **Runs locally.**

## 1. Theory

### 1.1 Dimensions of data quality
Completeness (nulls, missing partitions), validity (types, ranges, formats, allowed values),
uniqueness (keys), consistency (referential integrity, cross-table totals), timeliness/freshness,
and accuracy (matches reality; usually checked by reconciliation with the source).

### 1.2 Where checks go
- **Unit tests** on transformation functions with tiny hand-written DataFrames (pytest + chispa).
  This is what most teams lack and what interviewers love to hear about.
- **Contracts at ingestion:** expected schema; reject or rescue (`_rescued_data`) what does not fit.
- **Expectations at layer boundaries** (bronze → silver): row-level rules with an action:
  *warn* (keep, record metric), *drop* (remove, record), *fail* (stop the update). In Lakeflow pipelines:
  `@dp.expect`, `@dp.expect_or_drop`, `@dp.expect_or_fail`, `expect_all_*`; in SQL
  `CONSTRAINT valid_id EXPECT (id IS NOT NULL) ON VIOLATION DROP ROW`.
- **Quarantine pattern:** instead of dropping, route failing rows with the rule names to a quarantine
  table so they can be fixed and replayed.
- **Table-level checks:** row counts vs source, uniqueness, freshness, distribution drift.
  Databricks **data quality monitoring** (formerly Lakehouse Monitoring) and anomaly detection,
  Delta `CHECK` constraints, `NOT NULL`, and in Fabric: Data Activator alerts, Purview data quality.
- **Observability:** pipeline event logs, system tables, Azure Monitor / Log Analytics, Fabric
  Monitoring hub and workspace monitoring (Eventhouse-based logs).

### 1.3 Testing pyramid for data
Many unit tests (fast, local) → some integration tests (a full pipeline on sample data, like this
repo's projects) → few end-to-end checks in a staging environment → data checks in production.

## 2. Exercises (`exercises/quality.py`)
1. `check_expectations(df, rules)` – count violations per named SQL rule.
2. `split_valid_quarantine(df, rules)` – valid rows, and quarantined rows with `failed_rules` (array).
3. `assert_schema(df, expected)` – precise error messages for missing/extra/mistyped columns.
4. `profile(df)` – per-column null count, distinct count, min, max.

## 3. Resources
- [Manage data quality with pipeline expectations](https://learn.microsoft.com/azure/databricks/ldp/expectations) · [Expectation recommendations and patterns](https://learn.microsoft.com/azure/databricks/ldp/expectation-patterns)
- [Data quality monitoring](https://learn.microsoft.com/azure/databricks/data-quality-monitoring/) · [Delta constraints](https://learn.microsoft.com/azure/databricks/tables/constraints)
- [chispa](https://github.com/MrPowers/chispa) · [Great Expectations](https://docs.greatexpectations.io/) · [Soda](https://docs.soda.io/)
- [Fabric Monitoring hub](https://learn.microsoft.com/fabric/admin/monitoring-hub) · [Data Activator](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction)

## 4. Certification mapping
DP-750: expectations, monitoring, Azure Monitor/Log Analytics, troubleshooting. DP-700: "Monitor and
optimize" (30–35%). Databricks Associate §6, Pro §4 (monitoring/alerting, system tables).
