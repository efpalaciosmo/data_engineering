# How to · Copy data: the recipes

## Full load, safe to repeat
Sink *Pre-copy script* `TRUNCATE TABLE stg.orders` (or `DELETE ... WHERE load_date = ...` to replace
one slice). Without it, a retry appends the rows again.

## Incremental by watermark
Lookup old value → Lookup new maximum → Copy `> old AND <= new` → save the new value **after** the
load. See [lesson 3](../lessons/03_incremental_loads.md) and
[project 7.1](../../../projects/p7_data_factory_azure/01_incremental_warehouse.md).

## Upsert
Azure SQL sink → *Write behavior* **Upsert** with key columns. For anything more (type 2 history,
deletes), copy into staging and call a stored procedure.

## Large table
In order: copy only what changed; **partition** the source read (*Physical partitions of table* or
*Dynamic range* on an integer or date column); raise **parallel copies**; then raise **data
integration units**; and use **staging** when loading Synapse or across regions. Measure after each:
the run's *details* page shows where the time goes (queue, read, write).

## Files
| Need | Setting |
|---|---|
| all CSVs in a folder tree | wildcard path `*.csv`, *Recursively* |
| only files changed since the last run | *Filter by last modified* start and end |
| keep the folder structure | sink copy behavior *Preserve hierarchy* |
| one output file | *Merge files* (slow for big data) |
| delete after copying | *Delete files after completion*, or a Delete activity after success |
| know which file a row came from | additional column with `$$FILEPATH` |

## REST API
REST linked service and dataset; set **pagination rules** when the API gives a next link, a cursor or
an offset. It only paginates when the response is an object. For a top-level array, loop over
offsets with `ForEach` ([project 7.2](../../../projects/p7_data_factory_azure/02_open_data_ingestion.md)).

## Types and columns
The *Mapping* tab fixes names and types. Leave it empty for metadata-driven copies (mapping by name).
*Fault tolerance* can skip bad rows and log them: turn it on only if someone reads that log.
