-- Schemas and control tables. Run first.
IF SCHEMA_ID('etl') IS NULL EXEC('CREATE SCHEMA etl');
GO
IF SCHEMA_ID('dw') IS NULL EXEC('CREATE SCHEMA dw');
GO
IF SCHEMA_ID('stg') IS NULL EXEC('CREATE SCHEMA stg');
GO

DROP TABLE IF EXISTS etl.sources;
CREATE TABLE etl.sources (
  source_id        int IDENTITY(1,1) PRIMARY KEY,
  schema_name      sysname NOT NULL,
  table_name       sysname NOT NULL,
  key_columns      nvarchar(200) NOT NULL,          -- comma separated, used for the upsert
  watermark_column sysname NOT NULL DEFAULT 'updated_at',
  watermark_value  datetime2(3) NOT NULL DEFAULT '1900-01-01',
  enabled          bit NOT NULL DEFAULT 1
);
INSERT INTO etl.sources (schema_name, table_name, key_columns) VALUES
  ('src', 'customers', 'customer_id'),
  ('src', 'products', 'product_id'),
  ('src', 'stores', 'store_id'),
  ('src', 'orders', 'order_id'),
  ('src', 'order_items', 'order_id,product_id'),
  ('src', 'payments', 'payment_id');

DROP TABLE IF EXISTS etl.run_log;
CREATE TABLE etl.run_log (
  log_id     int IDENTITY(1,1) PRIMARY KEY,
  run_id     varchar(64) NOT NULL,
  source     nvarchar(200) NOT NULL,
  status     varchar(20) NOT NULL,
  rows_read  bigint NULL,
  message    nvarchar(4000) NULL,
  logged_at  datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE OR ALTER PROCEDURE etl.usp_finish_source
  @source_id int, @watermark datetime2(3), @rows bigint, @run_id varchar(64) AS
BEGIN
  SET XACT_ABORT ON;
  BEGIN TRANSACTION;
    UPDATE etl.sources SET watermark_value = @watermark WHERE source_id = @source_id;
    INSERT INTO etl.run_log (run_id, source, status, rows_read)
    SELECT @run_id, CONCAT(schema_name, '.', table_name), 'Succeeded', @rows
    FROM etl.sources WHERE source_id = @source_id;
  COMMIT;
END;
GO

CREATE OR ALTER PROCEDURE etl.usp_log
  @run_id varchar(64), @source nvarchar(200), @status varchar(20), @rows bigint = NULL,
  @message nvarchar(4000) = NULL AS
  INSERT INTO etl.run_log (run_id, source, status, rows_read, message)
  VALUES (@run_id, @source, @status, @rows, @message);
GO
