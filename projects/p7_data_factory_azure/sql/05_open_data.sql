-- Open data and file tables. Staging takes everything as text; the merge procedures type it.
DROP TABLE IF EXISTS stg.trm;
CREATE TABLE stg.trm (valor nvarchar(50), unidad nvarchar(20), vigenciadesde nvarchar(40), vigenciahasta nvarchar(40));
DROP TABLE IF EXISTS stg.divipola;
CREATE TABLE stg.divipola (cod_dpto nvarchar(10), dpto nvarchar(100), cod_mpio nvarchar(10), nom_mpio nvarchar(100),
  tipo_municipio nvarchar(60), longitud nvarchar(30), latitud nvarchar(30));
DROP TABLE IF EXISTS stg.contracts;
CREATE TABLE stg.contracts (
  id_contrato nvarchar(60), nit_entidad nvarchar(30), nombre_entidad nvarchar(400), departamento nvarchar(100),
  estado_contrato nvarchar(60), fecha_de_firma nvarchar(40), valor_del_contrato nvarchar(40),
  ultima_actualizacion nvarchar(40), nombre_supervisor nvarchar(400), tipo_de_documento_supervisor nvarchar(60),
  n_mero_de_documento_supervisor nvarchar(60), nombre_del_banco nvarchar(200), tipo_de_cuenta nvarchar(60),
  n_mero_de_cuenta nvarchar(60));
DROP TABLE IF EXISTS stg.sales;
CREATE TABLE stg.sales (sale_id nvarchar(30), sold_at nvarchar(40), store_id nvarchar(20), product_id nvarchar(20),
  quantity nvarchar(20), file_name nvarchar(200));

DROP TABLE IF EXISTS dw.trm;
CREATE TABLE dw.trm (valid_from date PRIMARY KEY, valid_to date NOT NULL, cop_per_usd decimal(12,2) NOT NULL);
DROP TABLE IF EXISTS dw.municipality;
CREATE TABLE dw.municipality (cod_mpio char(5) PRIMARY KEY, cod_dpto char(2), department nvarchar(100),
  name nvarchar(100), kind nvarchar(60), longitude decimal(10,6), latitude decimal(10,6));
DROP TABLE IF EXISTS dw.contract;
-- Personal data is masked: only principals with UNMASK see it in clear.
CREATE TABLE dw.contract (
  contract_id nvarchar(60) PRIMARY KEY, entity_nit nvarchar(30), entity_name nvarchar(400), department nvarchar(100),
  status nvarchar(60), signed_on date, amount_cop decimal(20,2), updated_at datetime2(0),
  supervisor_name nvarchar(400) MASKED WITH (FUNCTION = 'partial(1,"***",0)'),
  supervisor_doc_type nvarchar(60),
  supervisor_doc nvarchar(60) MASKED WITH (FUNCTION = 'partial(0,"XXXXXX",3)'),
  bank_name nvarchar(200), account_type nvarchar(60),
  account_number nvarchar(60) MASKED WITH (FUNCTION = 'partial(0,"XXXXXX",4)'));
DROP TABLE IF EXISTS dw.sales;
CREATE TABLE dw.sales (sale_id int PRIMARY KEY, sold_at datetime2(0), store_id int, product_id int, quantity int,
  file_name nvarchar(200));
GO

CREATE OR ALTER PROCEDURE dw.usp_merge_trm AS
  MERGE dw.trm AS t
  USING (SELECT TRY_CONVERT(date, LEFT(vigenciadesde, 10)) AS valid_from,
                MAX(TRY_CONVERT(date, LEFT(vigenciahasta, 10))) AS valid_to,
                MAX(TRY_CONVERT(decimal(12,2), valor)) AS cop_per_usd
         FROM stg.trm GROUP BY TRY_CONVERT(date, LEFT(vigenciadesde, 10))) AS s
  ON t.valid_from = s.valid_from
  WHEN MATCHED THEN UPDATE SET valid_to = s.valid_to, cop_per_usd = s.cop_per_usd
  WHEN NOT MATCHED AND s.valid_from IS NOT NULL THEN
    INSERT (valid_from, valid_to, cop_per_usd) VALUES (s.valid_from, s.valid_to, s.cop_per_usd);
GO

CREATE OR ALTER PROCEDURE dw.usp_merge_divipola AS
  MERGE dw.municipality AS t
  USING (SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY cod_mpio ORDER BY nom_mpio) AS rn FROM stg.divipola) x
         WHERE rn = 1) AS s
  ON t.cod_mpio = s.cod_mpio
  WHEN MATCHED THEN UPDATE SET name = s.nom_mpio, department = s.dpto
  WHEN NOT MATCHED THEN INSERT (cod_mpio, cod_dpto, department, name, kind, longitude, latitude)
    VALUES (s.cod_mpio, s.cod_dpto, s.dpto, s.nom_mpio, s.tipo_municipio,
            TRY_CONVERT(decimal(10,6), REPLACE(s.longitud, ',', '.')),
            TRY_CONVERT(decimal(10,6), REPLACE(s.latitud, ',', '.')));
GO

CREATE OR ALTER PROCEDURE dw.usp_merge_contracts AS
  MERGE dw.contract AS t
  USING (SELECT * FROM (
           SELECT *, ROW_NUMBER() OVER (PARTITION BY id_contrato ORDER BY ultima_actualizacion DESC) AS rn
           FROM stg.contracts) x
         WHERE rn = 1 AND id_contrato IS NOT NULL) AS s
  ON t.contract_id = s.id_contrato
  WHEN MATCHED THEN UPDATE SET
    status = s.estado_contrato, amount_cop = TRY_CONVERT(decimal(20,2), s.valor_del_contrato),
    updated_at = TRY_CONVERT(datetime2(0), s.ultima_actualizacion),
    supervisor_name = s.nombre_supervisor, supervisor_doc = s.n_mero_de_documento_supervisor,
    bank_name = s.nombre_del_banco, account_type = s.tipo_de_cuenta, account_number = s.n_mero_de_cuenta
  WHEN NOT MATCHED THEN INSERT
    (contract_id, entity_nit, entity_name, department, status, signed_on, amount_cop, updated_at,
     supervisor_name, supervisor_doc_type, supervisor_doc, bank_name, account_type, account_number)
  VALUES (s.id_contrato, s.nit_entidad, s.nombre_entidad, s.departamento, s.estado_contrato,
    TRY_CONVERT(date, LEFT(s.fecha_de_firma, 10)), TRY_CONVERT(decimal(20,2), s.valor_del_contrato),
    TRY_CONVERT(datetime2(0), s.ultima_actualizacion), s.nombre_supervisor, s.tipo_de_documento_supervisor,
    s.n_mero_de_documento_supervisor, s.nombre_del_banco, s.tipo_de_cuenta, s.n_mero_de_cuenta);
GO

CREATE OR ALTER PROCEDURE dw.usp_merge_sales @file nvarchar(200) AS
  MERGE dw.sales AS t
  USING (SELECT * FROM (
           SELECT *, ROW_NUMBER() OVER (PARTITION BY sale_id ORDER BY sold_at DESC) AS rn
           FROM stg.sales WHERE file_name = @file) x
         WHERE rn = 1 AND TRY_CONVERT(int, sale_id) IS NOT NULL) AS s
  ON t.sale_id = TRY_CONVERT(int, s.sale_id)
  WHEN MATCHED THEN UPDATE SET quantity = TRY_CONVERT(int, s.quantity), file_name = s.file_name
  WHEN NOT MATCHED THEN INSERT (sale_id, sold_at, store_id, product_id, quantity, file_name)
    VALUES (TRY_CONVERT(int, s.sale_id), TRY_CONVERT(datetime2(0), s.sold_at), TRY_CONVERT(int, s.store_id),
            TRY_CONVERT(int, s.product_id), TRY_CONVERT(int, s.quantity), s.file_name);
GO
