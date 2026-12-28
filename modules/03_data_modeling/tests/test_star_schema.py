from datetime import date

import duckdb
import pytest

from de_course.exercises import read_sql

SETUP = """
CREATE TABLE customers(customer_id INT, email TEXT, full_name TEXT, city TEXT, updated_at TIMESTAMP);
INSERT INTO customers VALUES
  (20,'b@x','Bea','Cali','2024-01-01'),(10,'a@x','Ana','Bogota','2024-01-01');
CREATE TABLE products(product_id INT, sku TEXT, name TEXT, category TEXT, unit_price DOUBLE, updated_at TIMESTAMP);
INSERT INTO products VALUES
  (2,'SKU-2','Mouse','Peripherals',20,'2024-01-01'),(1,'SKU-1','Laptop','Computers',1000,'2024-01-01');
CREATE TABLE orders(order_id INT, customer_id INT, status TEXT, ordered_at TIMESTAMP, updated_at TIMESTAMP);
INSERT INTO orders VALUES
  (100,10,'paid','2024-01-30 10:00','2024-01-30'),
  (101,20,'shipped','2024-02-02 23:59','2024-02-03'),
  (102,10,'cancelled','2024-02-01 08:00','2024-02-01'),
  (103,99,'placed','2024-02-03 12:00','2024-02-03');
CREATE TABLE order_lines(order_id INT, line_no INT, product_id INT, quantity INT, unit_price DOUBLE);
INSERT INTO order_lines VALUES
  (100,1,1,1,950),(100,2,2,2,20),
  (101,1,2,3,18),
  (102,1,1,1,1000),
  (103,1,77,4,5);
"""


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    c.execute(SETUP)
    c.execute(read_sql("03_data_modeling", "build_star.sql"))
    return c


def q(con, sql):
    return con.execute(sql).fetchall()


def test_dim_customer(con):
    assert q(con, "SELECT customer_key, customer_id, full_name, city FROM dim_customer ORDER BY customer_key") == [
        (-1, None, "Unknown", "Unknown"), (1, 10, "Ana", "Bogota"), (2, 20, "Bea", "Cali")
    ]


def test_dim_product(con):
    assert q(con, "SELECT product_key, product_id, sku FROM dim_product ORDER BY product_key") == [
        (-1, None, "Unknown"), (1, 1, "SKU-1"), (2, 2, "SKU-2")
    ]


def test_dim_date_continuous(con):
    rows = q(con, "SELECT date_key, date, day_of_week, is_weekend FROM dim_date ORDER BY date")
    assert rows[0][:2] == (20240130, date(2024, 1, 30))
    assert rows[-1][:2] == (20240203, date(2024, 2, 3))
    assert len(rows) == 5
    # 2024-02-03 is a Saturday
    assert rows[-1][2:] == (6, True)
    assert rows[0][2:] == (2, False)


def test_fact_grain_and_keys(con):
    rows = q(con, """
        SELECT order_id, line_no, date_key, customer_key, product_key, quantity, line_amount
        FROM fact_order_line ORDER BY order_id, line_no""")
    assert rows == [
        (100, 1, 20240130, 1, 1, 1, 950.0),
        (100, 2, 20240130, 1, 2, 2, 40.0),
        (101, 1, 20240202, 2, 2, 3, 54.0),
        (103, 1, 20240203, -1, -1, 4, 20.0),
    ]
    # every fact row joins to every dimension (no orphans)
    orphans = q(con, """
        SELECT count(*) FROM fact_order_line f
        LEFT JOIN dim_customer c USING (customer_key)
        LEFT JOIN dim_product p USING (product_key)
        LEFT JOIN dim_date d USING (date_key)
        WHERE c.customer_key IS NULL OR p.product_key IS NULL OR d.date_key IS NULL""")
    assert orphans == [(0,)]
