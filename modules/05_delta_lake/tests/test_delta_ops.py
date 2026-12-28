from datetime import datetime

import pytest

from de_course.exercises import load

pytestmark = [pytest.mark.spark, pytest.mark.delta, pytest.mark.jvm]
m = load("05_delta_lake", "delta_ops.py")


def rows(df, *cols):
    return sorted(tuple(r) for r in df.select(*cols).collect())


def test_upsert_creates_then_merges(spark, tmp_path):
    path = str(tmp_path / "customers")
    m.upsert(spark, path, spark.createDataFrame([(1, "a"), (2, "b")], "id long, name string"), "id")
    m.upsert(spark, path, spark.createDataFrame([(2, "bb"), (3, "c")], "id long, name string"), "id")
    assert rows(spark.read.format("delta").load(path), "id", "name") == [(1, "a"), (2, "bb"), (3, "c")]


def test_scd2_merge_and_idempotency(spark, tmp_path):
    path = str(tmp_path / "dim_customer")
    t1, t2 = datetime(2024, 1, 1), datetime(2024, 2, 1)
    schema = "customer_id long, city string, segment string, effective_at timestamp"
    first = spark.createDataFrame([(1, "Bogota", "A", t1), (2, "Cali", None, t1)], schema)
    m.scd2_merge(spark, path, first, "customer_id", ["city", "segment"], "effective_at")

    second = spark.createDataFrame(
        [(1, "Medellin", "A", t2), (2, "Cali", None, t2), (3, "Pasto", "B", t2)], schema
    )
    m.scd2_merge(spark, path, second, "customer_id", ["city", "segment"], "effective_at")
    expected = [
        (1, "Bogota", t1, t2, False),
        (1, "Medellin", t2, None, True),
        (2, "Cali", t1, None, True),
        (3, "Pasto", t2, None, True),
    ]
    cols = ("customer_id", "city", "valid_from", "valid_to", "is_current")
    got = sorted(spark.read.format("delta").load(path).select(*cols).collect(), key=lambda r: (r[0], r[2]))
    assert [tuple(r) for r in got] == expected

    # rerunning the same batch must not change anything (idempotent)
    m.scd2_merge(spark, path, second, "customer_id", ["city", "segment"], "effective_at")
    got2 = sorted(spark.read.format("delta").load(path).select(*cols).collect(), key=lambda r: (r[0], r[2]))
    assert [tuple(r) for r in got2] == expected


def test_read_version_enable_cdf_changes_between(spark, tmp_path):
    path = str(tmp_path / "t")
    spark.createDataFrame([(1, "a"), (2, "b")], "id long, name string").write.format("delta").save(path)  # v0
    m.enable_cdf(spark, path)  # v1
    m.upsert(spark, path, spark.createDataFrame([(2, "bb"), (3, "c")], "id long, name string"), "id")  # v2
    assert rows(m.read_version(spark, path, 0), "id", "name") == [(1, "a"), (2, "b")]
    changes = m.changes_between(spark, path, 2, 2)
    assert rows(changes, "_change_type", "id", "name") == [
        ("insert", 3, "c"), ("update_postimage", 2, "bb"), ("update_preimage", 2, "b")
    ]


def test_append_with_schema_evolution(spark, tmp_path):
    path = str(tmp_path / "events")
    spark.createDataFrame([(1, "click")], "id long, kind string").write.format("delta").save(path)
    m.append_with_schema_evolution(
        spark.createDataFrame([(2, "view", "mobile")], "id long, kind string, device string"), path
    )
    assert rows(spark.read.format("delta").load(path), "id", "kind", "device") == [
        (1, "click", None), (2, "view", "mobile")
    ]


def test_compact_and_operations_history(spark, tmp_path):
    path = str(tmp_path / "small_files")
    for i in range(5):
        spark.createDataFrame([(i,)], "id long").write.format("delta").mode("append").save(path)
    before, after = m.compact(spark, path)
    assert before >= 5 and after == 1
    ops = m.operations_history(spark, path)
    assert ops[0] == "WRITE" and ops[-1] == "OPTIMIZE" and len(ops) == 6
