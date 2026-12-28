# Lab 03 · Warehouse, T-SQL and security

1. Create Warehouse `wh_sales`. Build the star schema from module 03 in T-SQL:
   `CREATE TABLE dbo.dim_customer (...)`, load with `INSERT ... SELECT` from the lakehouse SQL endpoint
   using three-part names (`lh_silver.dbo.silver_customers`), or `COPY INTO` from storage.
2. Solve `exercises/warehouse_exercises.sql`.
3. **Security:**
   - Dynamic data masking on `email` (`MASKED WITH (FUNCTION = 'email()')`), grant `UNMASK` to one role.
   - Row-level security: a predicate function + security policy so sales reps see only their region.
   - Column-level security: `GRANT SELECT ON dbo.dim_customer (customer_id, city) TO [role]`.
   - Test with `EXECUTE AS USER` where possible, or with a second account in the trial tenant.
4. **Time travel and clones:** `SELECT ... FOR TIMESTAMP AS OF '...'`; `CREATE TABLE dbo.fact_backup AS CLONE OF dbo.fact_order_line`.
5. **Query insights:** find your 5 slowest queries in `queryinsights.exec_requests_history`.
6. Explain: SQL analytics endpoint vs Warehouse; why RLS defined in the Warehouse does not protect the
   underlying Delta files read via Spark (and what OneLake security does about it).
