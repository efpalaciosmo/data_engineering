"""Graded exercises of module 05: exercises/easy.py, exercises/medium.py and gold_from_changes.

    uv run pytest modules/05_delta_lake                 # everything
    uv run pytest modules/05_delta_lake -k apply_cdc    # just one
"""

import pytest

from de_course.exercises import load

pytestmark = [pytest.mark.spark, pytest.mark.delta, pytest.mark.jvm]
easy = load("05_delta_lake", "easy.py")
medium = load("05_delta_lake", "medium.py")
ops = load("05_delta_lake", "delta_ops.py")

PEOPLE = "id long, name string, seq int"


def read(spark, path, *order):
    return [tuple(r) for r in spark.read.format("delta").load(path).orderBy(*order).collect()]


@pytest.fixture
def products(spark, tmp_path):
    path = str(tmp_path / "products")
    spark.createDataFrame(
        [(1, "tools", 10.0), (2, "tools", 19.99), (3, "food", 5.0)], "product_id long, category string, price double"
    ).write.format("delta").save(path)
    return path


def test_write_table_replaces(spark, tmp_path):
    path = str(tmp_path / "t")
    easy.write_table(spark.createDataFrame([(1,)], "id long"), path)
    easy.write_table(spark.createDataFrame([(2,)], "id long"), path)
    assert read(spark, path, "id") == [(2,)]


def test_latest_version(spark, tmp_path):
    path = str(tmp_path / "t")
    df = spark.createDataFrame([(1,)], "id long")
    df.write.format("delta").save(path)
    assert easy.latest_version(spark, path) == 0
    df.write.format("delta").mode("append").save(path)
    assert easy.latest_version(spark, path) == 1


def test_restore_version(spark, products):
    spark.sql(f"DELETE FROM delta.`{products}`")
    easy.restore_version(spark, products, 0)
    assert len(read(spark, products, "product_id")) == 3
    assert spark.sql(f"DESCRIBE HISTORY delta.`{products}`").count() == 3


def test_delete_rows(spark, products):
    assert easy.delete_rows(spark, products, "category = 'tools'") == 2
    assert [r[0] for r in read(spark, products, "product_id")] == [3]


def test_raise_prices(spark, products):
    easy.raise_prices(spark, products, "tools", 10)
    assert [r[2] for r in read(spark, products, "product_id")] == [11.0, 21.99, 5.0]


def test_merge_latest(spark, tmp_path):
    path = str(tmp_path / "people")
    spark.createDataFrame([(1, "a", 5), (2, "b", 5)], PEOPLE).write.format("delta").save(path)
    batch = spark.createDataFrame([(1, "new", 7), (1, "newer", 8), (2, "late", 3), (3, "c", 1)], PEOPLE)
    medium.merge_latest(spark, path, batch, "id", "seq")
    medium.merge_latest(spark, path, batch, "id", "seq")
    assert read(spark, path, "id") == [(1, "newer", 8), (2, "b", 5), (3, "c", 1)]


def test_apply_cdc(spark, tmp_path):
    path = str(tmp_path / "people")
    spark.createDataFrame([(1, "a", 5), (2, "b", 5), (3, "c", 5)], PEOPLE).write.format("delta").save(path)
    feed = spark.createDataFrame(
        [
            (1, "a2", "U", 6), (1, "a3", "U", 7),       # keep the last
            (2, "b", "D", 9), (2, "b2", "U", 8),        # the delete is newest
            (3, "old", "U", 2),                         # older than the target: ignore
            (4, "d", "I", 1),
            (5, "e", "I", 1), (5, "e", "D", 2),         # inserted and deleted in the same batch
        ],
        "id long, name string, op string, seq int",
    )
    medium.apply_cdc(spark, path, feed)
    medium.apply_cdc(spark, path, feed)
    assert read(spark, path, "id") == [(1, "a3", 7), (3, "c", 5), (4, "d", 1)]


def test_replace_day(spark, tmp_path):
    path = str(tmp_path / "daily")
    schema = "day string, amount int"
    spark.createDataFrame([("d1", 1), ("d2", 2), ("d2", 3)], schema).write.format("delta").save(path)
    batch = spark.createDataFrame([("d2", 9)], schema)
    medium.replace_day(batch, path, "d2")
    medium.replace_day(batch, path, "d2")
    assert read(spark, path, "day", "amount") == [("d1", 1), ("d2", 9)]


def test_add_check(spark, products):
    medium.add_check(spark, products, "positive_price", "price > 0")
    bad = spark.createDataFrame([(4, "food", -1.0)], "product_id long, category string, price double")
    with pytest.raises(Exception, match="positive_price"):
        bad.write.format("delta").mode("append").save(products)


def test_create_clustered(spark, tmp_path):
    path = str(tmp_path / "trips")
    df = spark.createDataFrame([(1, "Bogota"), (2, "Cali")], "trip_id bigint, city string")
    medium.create_clustered(spark, path, df, ["city"])
    detail = spark.sql(f"DESCRIBE DETAIL delta.`{path}`").first()
    assert detail["clusteringColumns"] == ["city"]
    assert spark.read.format("delta").load(path).count() == 2


def test_gold_from_changes(spark, tmp_path):
    path = str(tmp_path / "gold")
    spark.createDataFrame([("Bogota", 100.0), ("Cali", 50.0)], "city string, total double") \
        .write.format("delta").save(path)
    changes = spark.createDataFrame(
        [
            ("Bogota", 40.0, "update_preimage"), ("Bogota", 70.0, "update_postimage"),
            ("Cali", 20.0, "delete"), ("Pasto", 15.0, "insert"), ("Pasto", 5.0, "insert"),
        ],
        "city string, amount double, _change_type string",
    )
    ops.gold_from_changes(spark, path, changes)
    assert read(spark, path, "city") == [("Bogota", 130.0), ("Cali", 30.0), ("Pasto", 20.0)]
