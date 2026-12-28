from datetime import date, datetime

import duckdb
import pytest

from de_course.exercises import read_sql

MOD = "01_sql_for_data_engineering"


def run(filename: str, setup: str):
    con = duckdb.connect()
    con.execute(setup)
    return con.execute(read_sql(MOD, filename)).fetchall()


def test_01_latest_record():
    setup = """
    CREATE TABLE customers_raw(customer_id INT, email TEXT, updated_at TIMESTAMP, ingestion_id INT);
    INSERT INTO customers_raw VALUES
      (1,'a@x.com',  '2024-01-01 10:00',1),
      (1,'a2@x.com', '2024-01-03 10:00',2),
      (1,'a3@x.com', '2024-01-03 10:00',3),
      (2,'b@x.com',  '2024-01-02 09:00',4),
      (2,'b_old@x.com','2024-01-01 09:00',5),
      (3,'c@x.com',  '2024-01-05 00:00',6);
    """
    rows = run("hard/h01_latest_record.sql", setup)
    assert [(r[0], r[1]) for r in rows] == [(1, "a3@x.com"), (2, "b@x.com"), (3, "c@x.com")]
    assert rows[0][2] == datetime(2024, 1, 3, 10, 0)


def test_02_running_and_moving():
    setup = """
    CREATE TABLE orders(order_id INT, store_id INT, order_ts TIMESTAMP, amount DOUBLE);
    INSERT INTO orders VALUES
      (1,1,'2024-01-01 08:00',10),(2,1,'2024-01-01 19:00',20),
      (3,1,'2024-01-02 12:00',50),(4,1,'2024-01-05 12:00',20),
      (5,1,'2024-01-09 12:00',100),(6,2,'2024-01-01 12:00',5);
    """
    rows = run("hard/h02_running_and_moving.sql", setup)
    expected = [
        (1, date(2024, 1, 1), 30, 30, 30.0),
        (1, date(2024, 1, 2), 50, 80, 40.0),
        (1, date(2024, 1, 5), 20, 100, 33.33),
        (1, date(2024, 1, 9), 100, 200, 60.0),
        (2, date(2024, 1, 1), 5, 5, 5.0),
    ]
    assert len(rows) == len(expected)
    for got, exp in zip(rows, expected):
        assert got[0] == exp[0]
        assert got[1] == exp[1]
        assert got[2] == pytest.approx(exp[2])
        assert got[3] == pytest.approx(exp[3])
        assert float(got[4]) == pytest.approx(exp[4], abs=0.005)


def test_03_gaps_and_islands():
    setup = """
    CREATE TABLE logins(user_id INT, login_date DATE);
    INSERT INTO logins VALUES
      (1,'2024-01-01'),(1,'2024-01-02'),(1,'2024-01-02'),(1,'2024-01-03'),
      (1,'2024-01-05'),(1,'2024-01-06'),(1,'2024-01-10'),
      (2,'2024-01-01'),(2,'2024-01-03');
    """
    rows = run("hard/h03_gaps_and_islands.sql", setup)
    d = lambda s: date.fromisoformat(s)  # noqa: E731
    assert [tuple(r) for r in rows] == [
        (1, d("2024-01-01"), d("2024-01-03"), 3),
        (1, d("2024-01-05"), d("2024-01-06"), 2),
        (1, d("2024-01-10"), d("2024-01-10"), 1),
        (2, d("2024-01-01"), d("2024-01-01"), 1),
        (2, d("2024-01-03"), d("2024-01-03"), 1),
    ]


def test_04_sessionize():
    setup = """
    CREATE TABLE events(user_id INT, event_ts TIMESTAMP);
    INSERT INTO events VALUES
      (1,'2024-01-01 10:00'),(1,'2024-01-01 10:10'),(1,'2024-01-01 10:45'),
      (1,'2024-01-01 10:50'),(1,'2024-01-01 12:00'),(1,'2024-01-01 12:30'),
      (2,'2024-01-01 09:00');
    """
    rows = run("hard/h04_sessionize.sql", setup)
    t = lambda s: datetime.fromisoformat("2024-01-01 " + s)  # noqa: E731
    assert [tuple(r) for r in rows] == [
        (1, 1, t("10:00"), t("10:10"), 2),
        (1, 2, t("10:45"), t("10:50"), 2),
        (1, 3, t("12:00"), t("12:30"), 2),
        (2, 1, t("09:00"), t("09:00"), 1),
    ]


def test_05_point_in_time_join():
    setup = """
    CREATE TABLE dim_customer_scd2(customer_id INT, city TEXT, valid_from TIMESTAMP, valid_to TIMESTAMP);
    INSERT INTO dim_customer_scd2 VALUES
      (1,'Bogota','2024-01-01','2024-03-01'),(1,'Medellin','2024-03-01',NULL),
      (2,'Cali','2024-01-01',NULL);
    CREATE TABLE orders(order_id INT, customer_id INT, order_ts TIMESTAMP);
    INSERT INTO orders VALUES
      (100,1,'2024-02-15 10:00'),(101,1,'2024-03-01 00:00'),
      (102,2,'2024-05-01 00:00'),(103,3,'2024-01-10 00:00');
    """
    rows = run("hard/h05_point_in_time_join.sql", setup)
    assert [tuple(r) for r in rows] == [
        (100, 1, "Bogota"), (101, 1, "Medellin"), (102, 2, "Cali"), (103, 3, None)
    ]


def test_06_reconcile():
    setup = """
    CREATE TABLE source(id INT, name TEXT, amount DOUBLE);
    CREATE TABLE target(id INT, name TEXT, amount DOUBLE);
    INSERT INTO source VALUES (1,'a',10),(2,'b',20),(3,'c',30),(4,'d',NULL);
    INSERT INTO target VALUES (1,'a',10),(2,'b',25),(4,'d',NULL),(5,'e',50);
    """
    rows = run("hard/h06_reconcile.sql", setup)
    assert [tuple(r) for r in rows] == [
        ("changed", 2), ("missing_in_target", 3), ("unexpected_in_target", 5)
    ]
