# Data Factory project 2 · Open data: pagination, staging and personal data

Ingest three datasets from [datos.gov.co](https://www.datos.gov.co): the exchange rate, the
municipalities and public contracts, with **one** generic pipeline.

## Acceptance criteria
- [ ] One pipeline `pl_open_data`, run three times with different parameters.
- [ ] Every page lands in `lake/raw/<name>/run=<run id>/` before anything touches SQL.
- [ ] Staging holds text; `dw` holds proper types (dates, decimals, coordinates with a decimal point).
- [ ] Running twice does not duplicate rows.
- [ ] A user without `UNMASK` cannot read supervisor documents or account numbers.

## Step 1 · Why not the REST connector
The API returns a JSON **array** at the top level, and the REST connector does not paginate those.
So use the HTTP dataset `ds_datos_csv` and paginate yourself:

1. **Lookup** `CountRows`: relative URL `<dataset>.csv?$select=count(*)` plus `&$where=...`.
2. **ForEach** over the page numbers, batch count 4:
   ```text
   @range(0, div(add(int(activity('CountRows').output.firstRow.count), sub(pipeline().parameters.page_size, 1)),
                 pipeline().parameters.page_size))
   ```
3. Inside, **Copy** `PageToLake`: relative URL with `$order=:id&$limit=<page_size>&$offset=<item × page_size>`,
   sink `ds_lake_parquet`. `$order` matters: without a stable order, pages can overlap or skip rows.

## Step 2 · Stage and merge
4. **Copy** `Stage`: all the Parquet files of this run (wildcard `*.parquet`) into `stg.<name>`, with
   the pre-copy script `DELETE FROM stg.<name>`.
5. **Stored procedure** `dw.usp_merge_<name>` (dynamic name), then `etl.usp_log`.

## Step 3 · Run it three times
| `name` | `dataset` | `filter` | `columns` |
|---|---|---|---|
| `trm` | `32sa-8pi3` | | |
| `divipola` | `gdxc-w37w` | | |
| `contracts` | `jbjy-vk9h` | `fecha_de_firma>='2026-12-01'` | see below |

```text
id_contrato,nit_entidad,nombre_entidad,departamento,estado_contrato,fecha_de_firma,valor_del_contrato,ultima_actualizacion,nombre_supervisor,tipo_de_documento_supervisor,n_mero_de_documento_supervisor,nombre_del_banco,tipo_de_cuenta,n_mero_de_cuenta
```

December 2026 alone is some 35,000 contracts. Widen the filter slowly and watch the free database
allowance. Bank names and account numbers are filled only for contracts signed up to 2024: use a
filter such as `fecha_de_firma between '2024-11-01' and '2024-11-30'` to get them.

## Step 4 · Protect the personal data
`sql/05_open_data.sql` declares **dynamic data masks** on the personal columns. Check that they work:

```sql
CREATE USER analyst WITHOUT LOGIN;
GRANT SELECT ON dw.contract TO analyst;
EXECUTE AS USER = 'analyst';
SELECT TOP 5 supervisor_name, supervisor_doc, bank_name, account_number FROM dw.contract;
REVERT;
```

Then answer in your notes: the clear values are still in `stg.contracts` and in the lake. Who can
read those? (Fix it: no grants on `stg`, delete staging rows after the merge, restrict the storage
role, and add a lifecycle rule that expires `raw/contracts/`.) These are real people's data
(Colombian law 1581 of 2012): keep the storage private and delete the resource group when done.

## Extensions
- What happens when the filter matches no rows? Make the pipeline handle it.
- Load contracts incrementally by `ultima_actualizacion`, reusing project 1's watermark idea.
- Join contracts with `dw.trm` to express amounts in USD at the signing date (a range join).
- Schedule it daily, with a **tumbling window** trigger if you want backfill by window.
