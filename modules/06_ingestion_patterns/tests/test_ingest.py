import json
import sqlite3

import pytest

from de_course.exercises import load

m = load("06_ingestion_patterns", "ingest.py")


def write_jsonl(path, records):
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n")


@pytest.mark.spark
@pytest.mark.delta
@pytest.mark.jvm
def test_ingest_new_files_is_incremental(spark, tmp_path):
    from pyspark.sql.types import LongType, StringType, StructField, StructType

    src = tmp_path / "landing"
    src.mkdir()
    schema = StructType([StructField("id", LongType()), StructField("event", StringType())])
    target, ckpt = str(tmp_path / "bronze"), str(tmp_path / "_ckpt")

    write_jsonl(src / "f1.json", [{"id": 1, "event": "a"}, {"id": 2, "event": "b"}])
    assert m.ingest_new_files(spark, str(src), target, ckpt, schema) == 2
    assert m.ingest_new_files(spark, str(src), target, ckpt, schema) == 2  # rerun: nothing new
    write_jsonl(src / "f2.json", [{"id": 3, "event": "c"}])
    assert m.ingest_new_files(spark, str(src), target, ckpt, schema) == 3

    df = spark.read.format("delta").load(target)
    assert {"_ingested_at", "_source_file"} <= set(df.columns)
    files = {r[0].rsplit("/", 1)[-1] for r in df.select("_source_file").distinct().collect()}
    assert files == {"f1.json", "f2.json"}


def test_extract_incremental():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (id INTEGER, amount REAL, updated_at TEXT)")
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?)",
        [(1, 10.0, "2024-01-01T10:00"), (2, 20.0, "2024-01-01T11:00")],
    )
    rows, wm = m.extract_incremental(conn, "orders", "updated_at", None)
    assert [r["id"] for r in rows] == [1, 2] and wm == "2024-01-01T11:00"

    rows, wm2 = m.extract_incremental(conn, "orders", "updated_at", wm)
    assert rows == [] and wm2 == wm

    conn.execute("INSERT INTO orders VALUES (3, 5.0, '2024-01-01T12:00')")
    conn.execute("UPDATE orders SET amount = 25.0, updated_at = '2024-01-01T12:30' WHERE id = 2")
    rows, wm3 = m.extract_incremental(conn, "orders", "updated_at", wm2)
    assert [(r["id"], r["amount"]) for r in rows] == [(3, 5.0), (2, 25.0)]
    assert wm3 == "2024-01-01T12:30"


@pytest.mark.spark
@pytest.mark.delta
@pytest.mark.jvm
def test_apply_cdc(spark, tmp_path):
    path = str(tmp_path / "silver_customers")
    spark.createDataFrame(
        [(1, "ana", 5), (2, "bo", 5), (3, "cy", 9)], "id long, name string, seq long"
    ).write.format("delta").save(path)

    changes = spark.createDataFrame(
        [
            ("U", 1, "ana v2", 6),
            ("U", 1, "ana v3", 7),   # latest for key 1 wins
            ("D", 2, None, 6),       # delete key 2
            ("U", 3, "cy stale", 8),  # stale: target has seq 9
            ("I", 4, "di", 6),
            ("D", 5, None, 6),       # delete of unknown key: no-op
        ],
        "op string, id long, name string, seq long",
    )
    m.apply_cdc(spark, path, changes, "id", "seq")
    got = sorted(tuple(r) for r in spark.read.format("delta").load(path).select("id", "name", "seq").collect())
    assert got == [(1, "ana v3", 7), (3, "cy", 9), (4, "di", 6)]

    m.apply_cdc(spark, path, changes, "id", "seq")  # replay is a no-op
    got2 = sorted(tuple(r) for r in spark.read.format("delta").load(path).select("id", "name", "seq").collect())
    assert got2 == got
