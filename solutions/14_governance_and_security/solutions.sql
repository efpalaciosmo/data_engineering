-- 1
GRANT USE CATALOG ON CATALOG workspace TO `data_engineers`;
GRANT USE CATALOG ON CATALOG workspace TO `data_analysts`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA workspace.bronze TO `data_engineers`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA workspace.silver TO `data_engineers`;
GRANT USE SCHEMA, SELECT ON SCHEMA workspace.gold TO `data_analysts`;

-- 2
CREATE OR REPLACE FUNCTION workspace.silver.country_filter(country STRING)
RETURN is_account_group_member('admins') OR (is_account_group_member('sales_co') AND country = 'CO');
ALTER TABLE workspace.silver.customers SET ROW FILTER workspace.silver.country_filter ON (country);

-- 3
CREATE OR REPLACE FUNCTION workspace.silver.mask_email(email STRING)
RETURN CASE WHEN is_account_group_member('pii_readers') THEN email
            ELSE concat('***@', substring_index(email, '@', -1)) END;
ALTER TABLE workspace.silver.customers ALTER COLUMN email SET MASK workspace.silver.mask_email;

-- 4  (ABAC; creating policies needs MANAGE or ownership on the schema, and DBR 18+ / serverless)
CREATE GOVERNED TAG pii DESCRIPTION 'Personal data type' VALUES ('email', 'phone', 'document');
ALTER TABLE workspace.silver.customers ALTER COLUMN email SET TAGS ('pii' = 'email');
CREATE OR REPLACE FUNCTION workspace.silver.redact_email(email STRING)
RETURN concat('***@', substring_index(email, '@', -1));
CREATE POLICY mask_pii_email
ON SCHEMA workspace.silver
COLUMN MASK workspace.silver.redact_email
TO `account users` EXCEPT `pii_readers`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') AS email_col
ON COLUMN email_col;
-- Every table created later in silver with a column tagged pii=email is masked automatically.
-- Inspect with SHOW POLICIES ON SCHEMA workspace.silver and SHOW EFFECTIVE POLICIES.

-- 5
CREATE OR REPLACE TABLE workspace.silver.customers_pseudo AS
SELECT customer_id, country,
       sha2(concat(secret('pii', 'salt'), document_number), 256) AS doc_hash
FROM workspace.silver.customers;
-- The raw document_number stays only in bronze, readable by a small group.

-- 6
DELETE FROM workspace.bronze.customers_raw WHERE customer_id = 42;
DELETE FROM workspace.silver.customers WHERE customer_id = 42;
DELETE FROM workspace.gold.customers WHERE customer_id = 42;
-- Old data files still hold the rows (time travel). After the legal retention window:
VACUUM workspace.bronze.customers_raw;  -- default 7-day retention; never shorten it without understanding concurrent readers
VACUUM workspace.silver.customers;
VACUUM workspace.gold.customers;
-- With deletion vectors, run REORG TABLE ... APPLY (PURGE) first so the rows are physically rewritten.
-- Also: CDF/streaming checkpoints, downstream exports, ML features and backups need the same treatment.
-- A common design keeps PII in one small table keyed by customer_id so erasure touches one place.

-- 7
SELECT event_time, user_identity.email AS who, action_name
FROM system.access.audit
WHERE event_time >= current_timestamp() - INTERVAL 7 DAYS
  AND service_name = 'unityCatalog'
  AND request_params.full_name_arg = 'workspace.gold.customers'
ORDER BY event_time DESC;
-- Alternative: system.access.table_lineage where source_table_full_name = 'workspace.gold.customers'
-- and entity_type in ('NOTEBOOK','DASHBOARD',...) shows which assets read it.
