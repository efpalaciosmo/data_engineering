# Module 17 · Data Factory (Azure and Fabric)

> **Goal:** design and write ingestion pipelines the way Azure companies run them: parameterised,
> metadata-driven, incremental, safe to rerun and honest about failures.

**Time:** ~9 h · **Runs locally** on a teaching runner for pipeline JSON (`src/de_course/adf.py`), then
on a Fabric trial or an Azure factory.

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [Building blocks](lessons/01_building_blocks.md) | 2 h | linked services, datasets, IR, the Copy activity |
| 2 | [Expressions and control flow](lessons/02_expressions_and_control_flow.md) | 2.5 h | dynamic content, ForEach, metadata-driven loads |
| 3 | [Incremental loads](lessons/03_incremental_loads.md) | 2.5 h | watermarks, CDC, backfill |
| 4 | [Errors, monitoring and CI/CD](lessons/04_errors_monitoring_and_delivery.md) | 2 h | failure rules, triggers, releases |

## Exercises (9 pipelines, graded by tests)

| Level | Pipelines |
|---|---|
| **Easy** | `e01_copy_new_orders` · `e02_copy_many_tables` · `e03_skip_when_empty` |
| **Medium** | `m01_incremental_watermark` · `m02_metadata_driven` · `m03_retry_and_alert` |
| **Hard** | `h01_parent` + `h01_child` · `h02_backfill_window` |

Each file is a pipeline with an empty `activities` list; its `description` is the task.

```bash
uv run python -m de_course.adf modules/17_data_factory/exercises/easy/e01_copy_new_orders.json   # run it
uv run pytest modules/17_data_factory -k e01                                                     # grade it
```

## How to
| Guide | When you need to |
|---|---|
| [Connect to sources safely](labs/howto_1_connect.md) | managed identity, Key Vault, private sources |
| [Copy data](labs/howto_2_copy_recipes.md) | full, incremental, upsert, large tables, files, REST |
| [Debug and monitor](labs/howto_3_debug_and_monitor.md) | a run failed or is slow |
| [Schedule and react to events](labs/howto_4_triggers.md) | triggers and backfill |
| [Git and releases](labs/howto_5_git_and_release.md) | move from dev to prod |

## On real Azure
[Project 7](../../projects/p7_data_factory_azure/README.md): three end-to-end projects on one set of
resources (incremental warehouse, open data ingestion, file events with delivery), with the
infrastructure as Bicep and cost kept near zero while idle.

## Resources
- [Azure Data Factory: incremental copy tutorials](https://learn.microsoft.com/azure/data-factory/tutorial-incremental-copy-overview)
- [Expression language functions](https://learn.microsoft.com/azure/data-factory/control-flow-expression-language-functions)
- [Pipeline failure and error handling](https://learn.microsoft.com/azure/data-factory/tutorial-pipeline-failure-error-handling)
- [Fabric and Azure Data Factory compared](https://learn.microsoft.com/fabric/data-factory/compare-fabric-data-factory-and-azure-data-factory)
