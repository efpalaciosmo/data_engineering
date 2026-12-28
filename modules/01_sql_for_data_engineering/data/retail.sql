-- Small retail dataset used by every lesson and graded exercise in module 01.
-- Small on purpose: you can read every table and check every answer by hand.
-- Load it into DuckDB:   duckdb retail.duckdb < modules/01_sql_for_data_engineering/data/retail.sql
-- or in Python:          duckdb.connect().execute(open(path).read())

CREATE TABLE customers (
  customer_id INTEGER PRIMARY KEY,
  name        VARCHAR,
  email       VARCHAR,          -- can be NULL
  country     VARCHAR,
  city        VARCHAR,          -- can be NULL
  signup_date DATE
);
INSERT INTO customers VALUES
  (1,  'Ana Gomez',      'ana@mail.com',      'CO', 'Bogota',    '2024-01-05'),
  (2,  'Luis Perez',     'luis@corp.co',      'CO', 'Medellin',  '2024-01-20'),
  (3,  'Marta Diaz',     NULL,                'CO', 'Cali',      '2024-02-02'),
  (4,  'John Smith',     'john@mail.com',     'US', 'Austin',    '2024-02-14'),
  (5,  'Sara Lee',       'sara@corp.co',      'US', NULL,        '2024-03-01'),
  (6,  'Pedro Ruiz',     'pedro@mail.com',    'MX', 'Monterrey', '2024-03-10'),
  (7,  'Elena Torres',   'elena@mail.com',    'MX', 'CDMX',      '2024-03-15'),
  (8,  ' camila  rojas', 'CAMILA@Mail.com',   'CO', 'Bogota',    '2024-04-01'),
  (9,  'Tom Brown',      NULL,                'US', 'Denver',    '2024-04-20'),
  (10, 'Nadia Khan',     'nadia@corp.co',     'CA', 'Toronto',   '2024-05-02');

CREATE TABLE products (
  product_id INTEGER PRIMARY KEY,
  name       VARCHAR,
  category   VARCHAR,
  unit_price DECIMAL(10,2),
  is_active  BOOLEAN
);
INSERT INTO products VALUES
  (1, 'Laptop 14',        'Electronics', 900.00, TRUE),
  (2, 'Headphones',       'Electronics',  80.00, TRUE),
  (3, 'USB-C Cable',      'Electronics',  10.00, TRUE),
  (4, 'Desk Chair',       'Furniture',   150.00, TRUE),
  (5, 'Standing Desk',    'Furniture',   400.00, TRUE),
  (6, 'Coffee Beans 1kg', 'Grocery',      20.00, TRUE),
  (7, 'Green Tea',        'Grocery',       8.00, FALSE),
  (8, 'Monitor 27',       'Electronics', 300.00, TRUE);

CREATE TABLE stores (
  store_id    INTEGER PRIMARY KEY,
  name        VARCHAR,
  city        VARCHAR,
  opened_date DATE
);
INSERT INTO stores VALUES
  (1, 'Online',        NULL,       '2023-01-01'),
  (2, 'Bogota Centro', 'Bogota',   '2023-06-01'),
  (3, 'Austin Mall',   'Austin',   '2024-02-01');

-- status: completed | cancelled | returned
CREATE TABLE orders (
  order_id    INTEGER PRIMARY KEY,
  customer_id INTEGER,
  store_id    INTEGER,
  order_ts    TIMESTAMP,
  status      VARCHAR
);
INSERT INTO orders VALUES
  (101, 1, 1, '2024-01-10 09:15', 'completed'),
  (102, 1, 2, '2024-01-25 18:40', 'completed'),
  (103, 2, 1, '2024-01-28 11:05', 'cancelled'),
  (104, 2, 2, '2024-02-03 14:20', 'completed'),
  (105, 3, 1, '2024-02-10 20:00', 'completed'),
  (106, 4, 3, '2024-02-20 10:30', 'completed'),
  (107, 4, 1, '2024-03-02 08:45', 'returned'),
  (108, 5, 1, '2024-03-05 13:10', 'completed'),
  (109, 1, 1, '2024-03-07 21:30', 'completed'),
  (110, 6, 1, '2024-03-12 16:00', 'completed'),
  (111, 7, 1, '2024-03-20 12:00', 'completed'),
  (112, 4, 3, '2024-04-02 17:25', 'completed'),
  (113, 8, 2, '2024-04-05 10:10', 'completed'),
  (114, 2, 2, '2024-04-18 19:45', 'completed'),
  (115, 6, 1, '2024-04-30 23:50', 'cancelled'),
  (116, 1, 2, '2024-05-03 09:00', 'completed'),
  (117, 9, 3, '2024-05-04 15:35', 'completed'),
  (118, 7, 1, '2024-05-20 11:11', 'completed');
-- customer 10 (Nadia) has no orders on purpose.

CREATE TABLE order_items (
  order_id   INTEGER,
  product_id INTEGER,
  quantity   INTEGER,
  unit_price DECIMAL(10,2),     -- price paid, can differ from the list price in products
  discount   DECIMAL(4,2)       -- fraction, 0.10 = 10% off
);
INSERT INTO order_items VALUES
  (101, 1, 1, 900.00, 0.00), (101, 3, 2, 10.00, 0.00),
  (102, 6, 3, 20.00, 0.00),
  (103, 5, 1, 400.00, 0.00),
  (104, 4, 2, 150.00, 0.10), (104, 3, 1, 10.00, 0.00),
  (105, 2, 1, 80.00, 0.00),  (105, 6, 2, 20.00, 0.00),
  (106, 8, 2, 300.00, 0.05),
  (107, 2, 1, 80.00, 0.00),
  (108, 1, 1, 850.00, 0.00), (108, 2, 1, 80.00, 0.00),
  (109, 6, 5, 20.00, 0.10),
  (110, 4, 1, 150.00, 0.00), (110, 5, 1, 400.00, 0.00),
  (111, 3, 4, 10.00, 0.00),
  (112, 2, 2, 75.00, 0.00),  (112, 3, 1, 10.00, 0.00),
  (113, 8, 1, 300.00, 0.00), (113, 6, 1, 20.00, 0.00),
  (114, 1, 1, 900.00, 0.10),
  (115, 6, 2, 20.00, 0.00),
  (116, 2, 1, 80.00, 0.00),  (116, 4, 1, 150.00, 0.00),
  (117, 6, 2, 20.00, 0.00),
  (118, 8, 1, 300.00, 0.00), (118, 3, 3, 10.00, 0.00);
-- product 7 (Green Tea) was never sold.

-- Payments: an order can be paid in more than one installment (this is what causes join fan-out).
CREATE TABLE payments (
  payment_id INTEGER PRIMARY KEY,
  order_id   INTEGER,
  amount     DECIMAL(10,2),
  method     VARCHAR
);
INSERT INTO payments VALUES
  (1, 101, 920.00, 'card'),
  (2, 102,  60.00, 'cash'),
  (3, 104, 150.00, 'card'), (4, 104, 130.00, 'card'),
  (5, 105, 120.00, 'card'),
  (6, 106, 570.00, 'transfer'),
  (7, 108, 930.00, 'card'),
  (8, 109,  90.00, 'cash'),
  (9, 110, 275.00, 'card'), (10, 110, 275.00, 'card'),
  (11, 111, 40.00, 'card'),
  (12, 112, 160.00, 'card'),
  (13, 113, 320.00, 'transfer'),
  (14, 114, 810.00, 'card'),
  (15, 116, 230.00, 'cash'),
  (16, 117,  40.00, 'card'),
  (17, 118, 330.00, 'card');

CREATE TABLE newsletter_subscribers (
  email         VARCHAR,
  subscribed_on DATE
);
INSERT INTO newsletter_subscribers VALUES
  ('ana@mail.com',   '2024-01-06'),
  ('john@mail.com',  '2024-02-15'),
  ('camila@mail.com','2024-04-02'),
  ('guest@web.com',  '2024-04-10'),
  (NULL,             '2024-05-01');

-- Clickstream for sessionization and funnels.
CREATE TABLE web_events (
  user_id    INTEGER,
  event_ts   TIMESTAMP,
  event_type VARCHAR,   -- view | add_to_cart | checkout
  page       VARCHAR
);
INSERT INTO web_events VALUES
  (1, '2024-03-07 20:50', 'view',        '/p/6'),
  (1, '2024-03-07 21:05', 'add_to_cart', '/p/6'),
  (1, '2024-03-07 21:28', 'checkout',    '/cart'),
  (1, '2024-03-08 09:00', 'view',        '/p/1'),
  (4, '2024-03-02 08:10', 'view',        '/p/2'),
  (4, '2024-03-02 08:40', 'add_to_cart', '/p/2'),
  (4, '2024-03-02 08:44', 'checkout',    '/cart'),
  (6, '2024-03-12 15:00', 'view',        '/p/4'),
  (6, '2024-03-12 15:20', 'view',        '/p/5'),
  (6, '2024-03-12 15:55', 'add_to_cart', '/p/5'),
  (6, '2024-03-12 15:58', 'checkout',    '/cart'),
  (10,'2024-05-02 10:00', 'view',        '/p/8'),
  (10,'2024-05-02 10:02', 'view',        '/p/2');

-- Raw landing table: amounts arrive as text, some are broken (what real files look like).
CREATE TABLE raw_refunds (
  refund_id   INTEGER,
  order_id    INTEGER,
  amount_text VARCHAR,
  refunded_on VARCHAR
);
INSERT INTO raw_refunds VALUES
  (1, 107, '80.00',  '2024-03-10'),
  (2, 112, '75',     '2024-04-09'),
  (3, 113, 'N/A',    '2024-04-12'),
  (4, 116, '1,000',  '2024-05-10'),
  (5, 118, ' 30.50 ','2024-05-25'),
  (6, 999, '12.00',  'yesterday'),
  (7, 998, '20.00',  '2024-05-28');

-- Daily snapshots of the customer table (what a full extract gives you). Used to build SCD2.
CREATE TABLE customer_snapshots (
  snapshot_date DATE,
  customer_id   INTEGER,
  city          VARCHAR
);
INSERT INTO customer_snapshots VALUES
  ('2024-01-01', 1, 'Bogota'),   ('2024-01-01', 2, 'Medellin'),
  ('2024-02-01', 1, 'Bogota'),   ('2024-02-01', 2, 'Cartagena'),
  ('2024-03-01', 1, 'Medellin'), ('2024-03-01', 2, 'Cartagena'),
  ('2024-04-01', 1, 'Medellin'), ('2024-04-01', 2, 'Medellin'),
  ('2024-05-01', 1, 'Bogota'),   ('2024-05-01', 2, 'Medellin');
