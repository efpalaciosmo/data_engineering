# Datasets

## Colombian open data

From [datos.gov.co](https://www.datos.gov.co), licence CC BY-SA 4.0. Download with:

```bash
uv run python scripts/download_colombia.py                  # 100,000 rows of each
uv run python scripts/download_colombia.py trm secop --limit 1000000
uv run python scripts/download_colombia.py secop --since 2019-01-01   # older contracts
```

Files land in `data/raw/colombia/` (not committed).

| Name | What | Publisher | Practise |
|---|---|---|---|
| `secop` | public contracts, all 95 columns (SECOP II), signed since `--since` (2023) | Colombia Compra Eficiente | big joins, skew, incremental loads by `ultima_actualizacion`, SCD |
| `trm` | COP/USD official rate with validity ranges | Superfinanciera | as-of (range) joins |
| `divipola` | municipality codes and coordinates | DANE | dimension loading, data typing |
| `hurto` | theft reports by municipality and day | Policía Nacional | dirty dates, aggregation, partitioning |
| `lluvia` | rain gauge readings | IDEAM | high volume time series, streaming replay, windows |

### Personal data in `secop`

The contracts include names, document numbers and, for contracts signed up to 2024, bank names and account
numbers of real people (`nombre_supervisor`, `n_mero_de_documento_supervisor`, `n_mero_de_cuenta` and others).
The portal publishes them for transparency, and Colombian law (1581 of 2012) still protects them as personal
data. Work with them like you would at a job:

- keep the files in `data/raw/` (ignored by git) or a private storage account; never commit them, paste rows
  into an issue or a chat, or publish a dashboard that shows them,
- expose them only through masked or restricted columns:
  [module 14](../modules/14_governance_and_security/) uses exactly these columns for masking and hashing,
- delete them when you finish practising.

### Traps in the data

| Dataset | Trap |
|---|---|
| `secop` | missing values are the text `No definido`; contracts since 2025 have no bank fields |
| `divipola` | coordinates use a decimal comma: `"-75,581775"` |
| `hurto` | dates are `dd/mm/yyyy` text; `codigo_dane` has 8 digits, the first 5 match `cod_mpio` |
| `trm` | one row covers a range of days (weekends and holidays) |
| codes | leading zeros: read `cod_dpto`, `cod_mpio`, `codigo_dane` as **text** |

```python
import duckdb

duckdb.sql("""
  SELECT d.dpto, count(*) AS rows, sum(h.cantidad) AS thefts
  FROM read_csv('data/raw/colombia/hurto.csv', all_varchar=false, types={'codigo_dane': 'VARCHAR'}) h
  JOIN read_csv('data/raw/colombia/divipola.csv', all_varchar=true) d
    ON left(h.codigo_dane, 5) = d.cod_mpio
  GROUP BY d.dpto
  ORDER BY thefts DESC
  LIMIT 10
""").show()
```

### Questions to answer (SQL first, then PySpark)

1. Value of contracts per department and month, in COP and in USD at the TRM of the signing date.
2. For each sector, the share of contract value won through direct awards (`Contratación directa`).
3. Suppliers of value to an entity: which entities spend most of their budget in December?
4. Thefts per municipality and year, with the change against the previous year.
5. Which weather stations reported no data for more than a day, and for how long?
6. Build a star schema from `secop` and `divipola`, with a type 2 dimension for the entity.

Use them in the projects: `secop` for incremental and CDC work (project 2) and for entity resolution of
public entities (project 6), `lluvia` as a replayed stream (project 3).

## Public datasets that interviews and courses use

| Dataset | Where | Why |
|---|---|---|
| **TPC-H** | DuckDB: `INSTALL tpch; LOAD tpch; CALL dbgen(sf=1);` · Databricks: `samples.tpch` | the standard schema for joins and tuning |
| **NYC taxi trips** | `scripts/download_nyc_taxi.py` · Databricks: `samples.nyctaxi` | volume, partitioning, time analysis |
| classic interview schemas | [module 18](../modules/18_interview_problems/) | employees, logins, trips, friends, transactions |
| the course shop | [module 01 data](../modules/01_sql_for_data_engineering/data/retail.sql) | every lesson of SQL, PySpark and modeling |
| AdventureWorks, Wide World Importers | [Microsoft SQL samples](https://learn.microsoft.com/sql/samples/) | OLTP to star schema, common in Microsoft shops |
