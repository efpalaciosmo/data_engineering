# Module 09 · Data quality, testing and observability

> **Goal:** make pipelines trustworthy: unit tests for transformations, data contracts and
> expectations at layer boundaries, quarantine instead of silent drops, and monitoring that tells you
> about a problem before a stakeholder does.

**Time:** ~8 h · **Runs locally.**

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · Testing data pipelines](lessons/01_testing_data_pipelines.md) | quality dimensions, checks in SQL, unit tests | 2 h |
| [2 · Expectations and quarantine](lessons/02_expectations_and_quarantine.md) | contracts, constraints, write-audit-publish | 2.5 h |
| [3 · Monitoring](lessons/03_monitoring.md) | reconciliation, freshness, anomalies, incidents | 2 h |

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
