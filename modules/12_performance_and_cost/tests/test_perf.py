import glob

import pytest

from de_course.exercises import load

pytestmark = pytest.mark.spark
m = load("12_performance_and_cost", "perf.py")


@pytest.mark.jvm
def test_join_strategy(spark):
    from pyspark.sql import functions as F

    big = spark.range(100_000).withColumn("k", F.col("id") % 100)
    small = spark.range(100).withColumnRenamed("id", "k")
    assert m.join_strategy(big.join(F.broadcast(small), "k")) == "broadcast_hash"
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
    spark.conf.set("spark.sql.adaptive.enabled", "false")
    try:
        assert m.join_strategy(big.join(small, "k")) == "sort_merge"
    finally:
        spark.conf.set("spark.sql.autoBroadcastJoinThreshold", str(10 * 1024 * 1024))
        spark.conf.set("spark.sql.adaptive.enabled", "true")


def test_skew_report(spark):
    rows = [("hot",)] * 90 + [("a",)] * 3 + [("b",)] * 3 + [("c",)] * 2 + [("d",)] * 2
    rep = m.skew_report(spark.createDataFrame(rows, "k string"), "k", top=2)
    assert rep["top"] == [("hot", 90), ("a", 3)]
    assert rep["ratio"] == pytest.approx(30.0)


def test_salted_join_equivalent(spark):
    from pyspark.sql import functions as F

    big = spark.range(5000).withColumn("k", F.when(F.col("id") < 4000, 0).otherwise(F.col("id") % 10))
    small = spark.createDataFrame([(i, f"name{i}") for i in range(10)], "k long, name string")
    expected = sorted(tuple(r) for r in big.join(small, "k").select("id", "k", "name").collect())
    got = sorted(tuple(r) for r in m.salted_join(big, small, "k", 8).select("id", "k", "name").collect())
    assert got == expected


@pytest.mark.jvm
def test_write_with_target_files(spark, tmp_path):
    path = str(tmp_path / "out")
    m.write_with_target_files(spark.range(10_000).repartition(17), path, 3)
    assert len(glob.glob(f"{path}/*.parquet")) == 3
