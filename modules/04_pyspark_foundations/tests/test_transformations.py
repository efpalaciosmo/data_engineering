from datetime import datetime

import pytest
from pyspark.sql import types as T

from de_course.exercises import load

pytestmark = pytest.mark.spark
m = load("04_pyspark_foundations", "transformations.py")

LINES = ["The cat sat.", "the CAT, the hat!", "", "Hat-trick"]
EXPECTED_WC = [("the", 3), ("cat", 2), ("hat", 2), ("sat", 1), ("trick", 1)]


@pytest.mark.jvm
def test_word_count_rdd(spark):
    assert m.word_count_rdd(spark, LINES) == EXPECTED_WC


def test_word_count_df(spark):
    df = spark.createDataFrame([(x,) for x in LINES], "line string")
    out = m.word_count_df(df)
    assert out.columns == ["word", "count"]
    assert [tuple(r) for r in out.collect()] == EXPECTED_WC


def test_clean_orders(spark):
    rows = [
        (" 1", "10", "5.5", " usd ", "2024-01-01 10:00:00"),
        ("1", "10", "7.0", "USD", "2024-01-02 10:00:00"),
        ("x", "11", "1.0", "eur", "2024-01-01 10:00:00"),
        ("2", " 11 ", "3", "eur", "2024-01-01 09:00:00"),
    ]
    df = spark.createDataFrame(rows, "order_id string, customer_id string, amount string, currency string, updated_at string")
    out = m.clean_orders(df)
    types = dict(out.dtypes)
    assert types == {"order_id": "bigint", "customer_id": "bigint", "amount": "double",
                     "currency": "string", "updated_at": "timestamp"}
    got = sorted(tuple(r) for r in out.select("order_id", "customer_id", "amount", "currency", "updated_at").collect())
    assert got == [
        (1, 10, 7.0, "USD", datetime(2024, 1, 2, 10, 0)),
        (2, 11, 3.0, "EUR", datetime(2024, 1, 1, 9, 0)),
    ]


def test_top_n_per_group(spark):
    df = spark.createDataFrame(
        [("a", "p1", 10), ("a", "p2", 30), ("a", "p3", 20), ("b", "p4", 5)],
        "category string, product string, sales int",
    )
    out = m.top_n_per_group(df, "category", "sales", 2)
    assert out.columns == ["category", "product", "sales"]
    assert sorted(tuple(r) for r in out.collect()) == [("a", "p2", 30), ("a", "p3", 20), ("b", "p4", 5)]


def test_explode_order_items(spark):
    schema = T.StructType([
        T.StructField("order_id", T.LongType()),
        T.StructField("customer", T.StructType([T.StructField("id", T.LongType()), T.StructField("name", T.StringType())])),
        T.StructField("items", T.ArrayType(T.StructType([
            T.StructField("sku", T.StringType()), T.StructField("qty", T.IntegerType()), T.StructField("price", T.DoubleType())]))),
    ])
    data = [
        (1, (7, "Ana"), [("A", 2, 1.5), ("B", 1, 10.0)]),
        (2, (8, "Bea"), []),
        (3, (7, "Ana"), [("A", 1, 1.5)]),
    ]
    out = m.explode_order_items(spark.createDataFrame(data, schema))
    assert out.columns == ["order_id", "customer_id", "sku", "qty", "price", "line_total"]
    assert sorted(tuple(r) for r in out.collect()) == [
        (1, 7, "A", 2, 1.5, 3.0), (1, 7, "B", 1, 10.0, 10.0), (3, 7, "A", 1, 1.5, 1.5)
    ]


def test_customer_ltv(spark):
    customers = spark.createDataFrame([(1, "Ana"), (2, "Bea"), (3, "Cy")], "customer_id long, name string")
    orders = spark.createDataFrame(
        [(10, 1, 5.0), (11, 1, 7.5), (12, 2, 1.0), (13, 99, 100.0)],
        "order_id long, customer_id long, amount double",
    )
    out = m.customer_ltv(customers, orders)
    assert sorted(tuple(r) for r in out.select("customer_id", "name", "n_orders", "total_amount").collect()) == [
        (1, "Ana", 2, 12.5), (2, "Bea", 1, 1.0), (3, "Cy", 0, 0.0)
    ]


def test_matrix_vector(spark):
    # M = [[1, 0, 2], [0, 0, 0], [3, 4, 0]], v = [1, 2, 3]  ->  x = [7, -, 11]
    matrix = spark.createDataFrame([(0, 0, 1.0), (0, 2, 2.0), (2, 0, 3.0), (2, 1, 4.0)], "i long, j long, value double")
    vector = spark.createDataFrame([(0, 1.0), (1, 2.0), (2, 3.0)], "j long, value double")
    out = m.matrix_vector(matrix, vector)
    assert [tuple(r) for r in out.collect()] == [(0, 7.0), (2, 11.0)]
