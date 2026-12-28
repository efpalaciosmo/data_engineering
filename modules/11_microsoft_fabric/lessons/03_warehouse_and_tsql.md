# Lesson 3 · The warehouse and T-SQL

**Time:** 2.5 h · **You will be able to:** load and transform a star schema in T-SQL, handle concurrency, look back in time, and find the slow query.

---

## 1. Why this matters

DP-700 tests T-SQL next to PySpark and KQL, and many data teams you will join are SQL first.

## 2. The idea

The Fabric warehouse is a distributed engine that stores **Delta tables** in OneLake and speaks
T-SQL. It is not SQL Server: there are no indexes to create, constraints are declared but **not
enforced**, and isolation is **snapshot** only.

## 3. Step by step

### 3.1 Load

```sql
COPY INTO stg.orders
FROM 'https://<account>.dfs.core.windows.net/landing/orders/*.csv'
WITH (FILE_TYPE = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',');
```

Read a lakehouse of the same workspace with three-part names, without copying files:

```sql
CREATE TABLE dbo.stg_customers AS
SELECT customer_id, name, city, segment
FROM lh_silver.dbo.silver_customers;
```

`CREATE TABLE AS SELECT` (CTAS) is the idiomatic way to build a table: one parallel operation,
types inferred from the query.

### 3.2 Upsert a dimension

```sql
CREATE OR ALTER PROCEDURE dbo.usp_load_dim_customer AS
BEGIN
    MERGE dbo.dim_customer AS t
    USING dbo.stg_customers AS s
        ON t.customer_id = s.customer_id
    WHEN MATCHED AND (t.city <> s.city OR t.segment <> s.segment) THEN
        UPDATE SET city = s.city, segment = s.segment
    WHEN NOT MATCHED THEN
        INSERT (customer_id, name, city, segment)
        VALUES (s.customer_id, s.name, s.city, s.segment);
END;
```

`<>` never matches a `NULL`: use `IS DISTINCT FROM` logic (or `COALESCE`) on nullable columns. The
dimension theory, including type 2, is in [module 03](../../03_data_modeling/lessons/03_history_scd.md).

### 3.3 Keys and constraints

```sql
ALTER TABLE dbo.dim_customer
ADD CONSTRAINT pk_dim_customer PRIMARY KEY NONCLUSTERED (customer_key) NOT ENFORCED;
```

`NOT ENFORCED` means the engine **trusts** you. It uses the declaration to optimise; a duplicate
key then gives wrong results instead of an error. Test uniqueness yourself:

```sql
SELECT customer_id, COUNT(*) FROM dbo.dim_customer GROUP BY customer_id HAVING COUNT(*) > 1;
```

### 3.4 Transactions and concurrency

```sql
BEGIN TRANSACTION;
    DELETE FROM dbo.fact_sales WHERE sale_date = '2027-01-05';
    INSERT INTO dbo.fact_sales SELECT * FROM stg.sales WHERE sale_date = '2027-01-05';
COMMIT;
```

Delete and insert of one day in one transaction: reruns give the same result, and readers never see
the hole. Under snapshot isolation readers are not blocked. Two transactions that update or delete
in the **same table** can conflict; one fails with a snapshot update conflict. Retry it, or
serialise writers per table.

### 3.5 Time travel and clones

```sql
SELECT COUNT(*) FROM dbo.fact_sales
OPTION (FOR TIMESTAMP AS OF '2027-01-04T06:00:00');          -- UTC, one hint for the whole query

CREATE TABLE dbo.fact_sales_backup AS CLONE OF dbo.fact_sales;   -- copies metadata, not data
```

Both work within the retention period (30 days by default).

### 3.6 Performance

- **Statistics** are created automatically when queries need them; `CREATE STATISTICS` and
  `UPDATE STATISTICS` when an estimate is clearly wrong after a big load.
- **Data clustering:** `CREATE TABLE ... WITH (CLUSTER BY (sale_date, customer_key))`, at most four
  columns, chosen at creation, for large tables filtered by those columns.
- Use the smallest correct types (`int`, `date`, `varchar(20)`) and load in large batches, not row
  by row `INSERT ... VALUES`.

Find what to fix:

```sql
SELECT TOP 10 start_time, total_elapsed_time_ms, data_scanned_remote_storage_mb, command
FROM queryinsights.exec_requests_history
ORDER BY total_elapsed_time_ms DESC;

SELECT * FROM queryinsights.long_running_queries;
SELECT session_id, start_time, status, command FROM sys.dm_exec_requests;   -- running now; KILL <session_id>
```

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| trusting a primary key to reject duplicates | silent double counting | test uniqueness in the load |
| singleton inserts in a loop | tiny files, very slow | set-based `INSERT ... SELECT` or `COPY INTO` |
| parallel procedures updating one table | snapshot conflicts | serialise or retry |
| `SELECT *` over wide facts | reads every column from storage | name the columns |
| security expected to apply to Spark | warehouse rules apply to T-SQL | see [lesson 5](05_security_and_governance.md) |

## 5. Recap

- `COPY INTO` to load files, CTAS to build, `MERGE` in a procedure to upsert.
- Constraints are not enforced; you check the data.
- Snapshot isolation: retry update conflicts.
- `queryinsights` is where slow queries show up.

## 6. Check yourself

1. You reload one day of a fact table every morning. How do you make it safe to rerun?
2. A report double counts after a load although `order_id` is a primary key.
3. A colleague dropped rows an hour ago by mistake. How do you recover them?

<details><summary>Answers</summary>

1. Delete the day and insert it again inside one transaction.
2. The key is not enforced; the load inserted duplicates. Deduplicate and add a check.
3. Query the table with `FOR TIMESTAMP AS OF` before the delete and insert the rows back, or clone
   the table at that time.
</details>

## 7. Practice

[Lab 03](../labs/lab03_warehouse_security.md) and the eight
[warehouse exercises](../exercises/warehouse_exercises.sql).
