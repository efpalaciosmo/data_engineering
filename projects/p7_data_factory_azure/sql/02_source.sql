-- Source system for the Data Factory projects: the course shop, as T-SQL.
-- Generated from modules/01_sql_for_data_engineering/data/retail.sql. Safe to run again.

IF SCHEMA_ID('src') IS NULL EXEC('CREATE SCHEMA src');
GO

DROP TABLE IF EXISTS src.customers;
CREATE TABLE src.customers (
  customer_id int NOT NULL,
  name nvarchar(100),
  email nvarchar(100),
  country nvarchar(100),
  city nvarchar(100),
  signup_date date,
  updated_at datetime2(3) NOT NULL CONSTRAINT df_customers_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_customers PRIMARY KEY (customer_id)
);
INSERT INTO src.customers (customer_id, name, email, country, city, signup_date) VALUES
  (1, N'Ana Gomez', N'ana@mail.com', N'CO', N'Bogota', N'2024-01-05'),
  (2, N'Luis Perez', N'luis@corp.co', N'CO', N'Medellin', N'2024-01-20'),
  (3, N'Marta Diaz', NULL, N'CO', N'Cali', N'2024-02-02'),
  (4, N'John Smith', N'john@mail.com', N'US', N'Austin', N'2024-02-14'),
  (5, N'Sara Lee', N'sara@corp.co', N'US', NULL, N'2024-03-01'),
  (6, N'Pedro Ruiz', N'pedro@mail.com', N'MX', N'Monterrey', N'2024-03-10'),
  (7, N'Elena Torres', N'elena@mail.com', N'MX', N'CDMX', N'2024-03-15'),
  (8, N' camila  rojas', N'CAMILA@Mail.com', N'CO', N'Bogota', N'2024-04-01'),
  (9, N'Tom Brown', NULL, N'US', N'Denver', N'2024-04-20'),
  (10, N'Nadia Khan', N'nadia@corp.co', N'CA', N'Toronto', N'2024-05-02');
GO

DROP TABLE IF EXISTS src.products;
CREATE TABLE src.products (
  product_id int NOT NULL,
  name nvarchar(100),
  category nvarchar(100),
  unit_price decimal(10,2),
  is_active bit,
  updated_at datetime2(3) NOT NULL CONSTRAINT df_products_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_products PRIMARY KEY (product_id)
);
INSERT INTO src.products (product_id, name, category, unit_price, is_active) VALUES
  (1, N'Laptop 14', N'Electronics', 900.00, 1),
  (2, N'Headphones', N'Electronics', 80.00, 1),
  (3, N'USB-C Cable', N'Electronics', 10.00, 1),
  (4, N'Desk Chair', N'Furniture', 150.00, 1),
  (5, N'Standing Desk', N'Furniture', 400.00, 1),
  (6, N'Coffee Beans 1kg', N'Grocery', 20.00, 1),
  (7, N'Green Tea', N'Grocery', 8.00, 0),
  (8, N'Monitor 27', N'Electronics', 300.00, 1);
GO

DROP TABLE IF EXISTS src.stores;
CREATE TABLE src.stores (
  store_id int NOT NULL,
  name nvarchar(100),
  city nvarchar(100),
  opened_date date,
  updated_at datetime2(3) NOT NULL CONSTRAINT df_stores_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_stores PRIMARY KEY (store_id)
);
INSERT INTO src.stores (store_id, name, city, opened_date) VALUES
  (1, N'Online', NULL, N'2023-01-01'),
  (2, N'Bogota Centro', N'Bogota', N'2023-06-01'),
  (3, N'Austin Mall', N'Austin', N'2024-02-01');
GO

DROP TABLE IF EXISTS src.orders;
CREATE TABLE src.orders (
  order_id int NOT NULL,
  customer_id int,
  store_id int,
  order_ts datetime2(3),
  status nvarchar(100),
  updated_at datetime2(3) NOT NULL CONSTRAINT df_orders_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_orders PRIMARY KEY (order_id)
);
INSERT INTO src.orders (order_id, customer_id, store_id, order_ts, status) VALUES
  (101, 1, 1, N'2024-01-10 09:15:00', N'completed'),
  (102, 1, 2, N'2024-01-25 18:40:00', N'completed'),
  (103, 2, 1, N'2024-01-28 11:05:00', N'cancelled'),
  (104, 2, 2, N'2024-02-03 14:20:00', N'completed'),
  (105, 3, 1, N'2024-02-10 20:00:00', N'completed'),
  (106, 4, 3, N'2024-02-20 10:30:00', N'completed'),
  (107, 4, 1, N'2024-03-02 08:45:00', N'returned'),
  (108, 5, 1, N'2024-03-05 13:10:00', N'completed'),
  (109, 1, 1, N'2024-03-07 21:30:00', N'completed'),
  (110, 6, 1, N'2024-03-12 16:00:00', N'completed'),
  (111, 7, 1, N'2024-03-20 12:00:00', N'completed'),
  (112, 4, 3, N'2024-04-02 17:25:00', N'completed'),
  (113, 8, 2, N'2024-04-05 10:10:00', N'completed'),
  (114, 2, 2, N'2024-04-18 19:45:00', N'completed'),
  (115, 6, 1, N'2024-04-30 23:50:00', N'cancelled'),
  (116, 1, 2, N'2024-05-03 09:00:00', N'completed'),
  (117, 9, 3, N'2024-05-04 15:35:00', N'completed'),
  (118, 7, 1, N'2024-05-20 11:11:00', N'completed');
GO

DROP TABLE IF EXISTS src.order_items;
CREATE TABLE src.order_items (
  order_id int NOT NULL,
  product_id int NOT NULL,
  quantity int,
  unit_price decimal(10,2),
  discount decimal(4,2),
  updated_at datetime2(3) NOT NULL CONSTRAINT df_order_items_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_order_items PRIMARY KEY (order_id, product_id)
);
INSERT INTO src.order_items (order_id, product_id, quantity, unit_price, discount) VALUES
  (101, 1, 1, 900.00, 0.00),
  (101, 3, 2, 10.00, 0.00),
  (102, 6, 3, 20.00, 0.00),
  (103, 5, 1, 400.00, 0.00),
  (104, 3, 1, 10.00, 0.00),
  (104, 4, 2, 150.00, 0.10),
  (105, 2, 1, 80.00, 0.00),
  (105, 6, 2, 20.00, 0.00),
  (106, 8, 2, 300.00, 0.05),
  (107, 2, 1, 80.00, 0.00),
  (108, 1, 1, 850.00, 0.00),
  (108, 2, 1, 80.00, 0.00),
  (109, 6, 5, 20.00, 0.10),
  (110, 4, 1, 150.00, 0.00),
  (110, 5, 1, 400.00, 0.00),
  (111, 3, 4, 10.00, 0.00),
  (112, 2, 2, 75.00, 0.00),
  (112, 3, 1, 10.00, 0.00),
  (113, 6, 1, 20.00, 0.00),
  (113, 8, 1, 300.00, 0.00),
  (114, 1, 1, 900.00, 0.10),
  (115, 6, 2, 20.00, 0.00),
  (116, 2, 1, 80.00, 0.00),
  (116, 4, 1, 150.00, 0.00),
  (117, 6, 2, 20.00, 0.00),
  (118, 3, 3, 10.00, 0.00),
  (118, 8, 1, 300.00, 0.00);
GO

DROP TABLE IF EXISTS src.payments;
CREATE TABLE src.payments (
  payment_id int NOT NULL,
  order_id int,
  amount decimal(10,2),
  method nvarchar(100),
  updated_at datetime2(3) NOT NULL CONSTRAINT df_payments_updated DEFAULT SYSUTCDATETIME(),
  CONSTRAINT pk_src_payments PRIMARY KEY (payment_id)
);
INSERT INTO src.payments (payment_id, order_id, amount, method) VALUES
  (1, 101, 920.00, N'card'),
  (2, 102, 60.00, N'cash'),
  (3, 104, 150.00, N'card'),
  (4, 104, 130.00, N'card'),
  (5, 105, 120.00, N'card'),
  (6, 106, 570.00, N'transfer'),
  (7, 108, 930.00, N'card'),
  (8, 109, 90.00, N'cash'),
  (9, 110, 275.00, N'card'),
  (10, 110, 275.00, N'card'),
  (11, 111, 40.00, N'card'),
  (12, 112, 160.00, N'card'),
  (13, 113, 320.00, N'transfer'),
  (14, 114, 810.00, N'card'),
  (15, 116, 230.00, N'cash'),
  (16, 117, 40.00, N'card'),
  (17, 118, 330.00, N'card');
GO
-- Targets (same columns, no defaults), created empty.

DROP TABLE IF EXISTS dw.customers;
CREATE TABLE dw.customers (
  customer_id int NOT NULL,
  name nvarchar(100),
  email nvarchar(100),
  country nvarchar(100),
  city nvarchar(100),
  signup_date date,
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_customers PRIMARY KEY (customer_id)
);

DROP TABLE IF EXISTS dw.products;
CREATE TABLE dw.products (
  product_id int NOT NULL,
  name nvarchar(100),
  category nvarchar(100),
  unit_price decimal(10,2),
  is_active bit,
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_products PRIMARY KEY (product_id)
);

DROP TABLE IF EXISTS dw.stores;
CREATE TABLE dw.stores (
  store_id int NOT NULL,
  name nvarchar(100),
  city nvarchar(100),
  opened_date date,
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_stores PRIMARY KEY (store_id)
);

DROP TABLE IF EXISTS dw.orders;
CREATE TABLE dw.orders (
  order_id int NOT NULL,
  customer_id int,
  store_id int,
  order_ts datetime2(3),
  status nvarchar(100),
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_orders PRIMARY KEY (order_id)
);

DROP TABLE IF EXISTS dw.order_items;
CREATE TABLE dw.order_items (
  order_id int NOT NULL,
  product_id int NOT NULL,
  quantity int,
  unit_price decimal(10,2),
  discount decimal(4,2),
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_order_items PRIMARY KEY (order_id, product_id)
);

DROP TABLE IF EXISTS dw.payments;
CREATE TABLE dw.payments (
  payment_id int NOT NULL,
  order_id int,
  amount decimal(10,2),
  method nvarchar(100),
  updated_at datetime2(3) NOT NULL,
  CONSTRAINT pk_dw_payments PRIMARY KEY (payment_id)
);
GO
