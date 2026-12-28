-- 1
WITH m AS (
    SELECT d.year, d.month, SUM(f.amount) AS revenue
    FROM dbo.fact_order_line f JOIN dbo.dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.month
)
SELECT year, month, revenue,
       100.0 * (revenue - LAG(revenue) OVER (ORDER BY year, month))
             / NULLIF(LAG(revenue) OVER (ORDER BY year, month), 0) AS mom_growth_pct
FROM m ORDER BY year, month;

-- 2
SELECT category, name, revenue
FROM (
    SELECT p.category, p.name, SUM(f.amount) AS revenue,
           DENSE_RANK() OVER (PARTITION BY p.category ORDER BY SUM(f.amount) DESC) AS rnk
    FROM dbo.fact_order_line f JOIN dbo.dim_product p ON f.product_key = p.product_key
    GROUP BY p.category, p.name
) x
WHERE rnk <= 3;

-- 3
CREATE OR ALTER VIEW dbo.vw_customer_360 AS
SELECT c.customer_id, c.name,
       MIN(d.date) AS first_order_date, MAX(d.date) AS last_order_date,
       COUNT(DISTINCT f.order_id) AS orders, SUM(f.amount) AS revenue,
       SUM(f.amount) / NULLIF(COUNT(DISTINCT f.order_id), 0) AS avg_basket
FROM dbo.dim_customer c
LEFT JOIN dbo.fact_order_line f ON f.customer_key = c.customer_key
LEFT JOIN dbo.dim_date d ON f.date_key = d.date_key
GROUP BY c.customer_id, c.name;

-- 4  (MERGE is supported in Fabric Warehouse; check current docs if your tenant lags)
CREATE OR ALTER PROCEDURE dbo.usp_upsert_dim_customer AS
BEGIN
    MERGE dbo.dim_customer AS t
    USING stg.customers AS s ON t.customer_id = s.customer_id
    WHEN MATCHED AND (ISNULL(t.name,'') <> ISNULL(s.name,'') OR ISNULL(t.city,'') <> ISNULL(s.city,'')
                      OR ISNULL(t.segment,'') <> ISNULL(s.segment,''))
        THEN UPDATE SET name = s.name, city = s.city, segment = s.segment
    WHEN NOT MATCHED BY TARGET
        THEN INSERT (customer_key, customer_id, name, city, segment)
             VALUES ((SELECT ISNULL(MAX(customer_key), 0) FROM dbo.dim_customer) + 1, s.customer_id, s.name, s.city, s.segment);
    -- Note: the subquery gives the same key to every inserted row in one statement. For several new
    -- customers, generate keys first: INSERT ... SELECT MAX(key) + ROW_NUMBER() OVER (ORDER BY customer_id).
END;

-- 5
COPY INTO stg.customers
FROM 'https://<storageaccount>.dfs.core.windows.net/<container>/customers/*.csv'
WITH (FILE_TYPE = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',');
-- From OneLake use the abfss/https path of the lakehouse Files folder.

-- 6
ALTER TABLE dbo.dim_customer ALTER COLUMN name ADD MASKED WITH (FUNCTION = 'partial(1, "xxxx", 0)');
GRANT UNMASK ON dbo.dim_customer TO analysts_pii;

-- 7
CREATE SCHEMA sec;
GO
CREATE FUNCTION sec.fn_city_filter(@city AS varchar(100))
RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS allowed
       FROM dbo.user_city uc
       WHERE uc.city = @city AND uc.user_name = USER_NAME();
GO
CREATE SECURITY POLICY sec.city_policy
ADD FILTER PREDICATE sec.fn_city_filter(city) ON dbo.dim_customer
WITH (STATE = ON);

-- 8
SELECT TOP 5 distributed_statement_id, login_name, total_elapsed_time_ms, LEFT(command, 200) AS command
FROM queryinsights.exec_requests_history
WHERE start_time >= DATEADD(day, -1, CAST(GETDATE() AS date)) AND start_time < CAST(GETDATE() AS date)
ORDER BY total_elapsed_time_ms DESC;
