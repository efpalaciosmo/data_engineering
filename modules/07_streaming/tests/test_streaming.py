from datetime import datetime

import pytest

from de_course.exercises import load

pytestmark = [pytest.mark.spark, pytest.mark.delta, pytest.mark.jvm]
m = load("07_streaming", "streaming.py")


def test_windowed_counts_batch(spark):
    ev = spark.createDataFrame(
        [
            (datetime(2024, 1, 1, 10, 1), "a"),
            (datetime(2024, 1, 1, 10, 4), "a"),
            (datetime(2024, 1, 1, 10, 7), "b"),
            (datetime(2024, 1, 1, 10, 12), "a"),
        ],
        "event_time timestamp, key string",
    )
    out = m.windowed_counts(ev, "10 minutes", "5 minutes")
    got = sorted((r.window_start.minute, r.key, r.n) for r in out.collect())
    assert got == [(0, "a", 2), (0, "b", 1), (10, "a", 1)]
    assert set(out.columns) == {"window_start", "window_end", "key", "n"}


def test_upsert_stream(spark, tmp_path):
    src, tgt, ck = str(tmp_path / "src"), str(tmp_path / "tgt"), str(tmp_path / "ck")
    schema = "id long, status string, ts timestamp"
    spark.createDataFrame([(1, "new", datetime(2024, 1, 1))], schema).write.format("delta").save(tgt)
    spark.createDataFrame(
        [(1, "paid", datetime(2024, 1, 2)), (1, "shipped", datetime(2024, 1, 3)), (2, "new", datetime(2024, 1, 2))],
        schema,
    ).write.format("delta").save(src)
    m.run_upsert_stream(spark, src, tgt, ck, "id", "ts")
    # a late, older update for id 1 must not win
    spark.createDataFrame([(1, "paid-late", datetime(2024, 1, 2, 12))], schema).write.format("delta").mode("append").save(src)
    m.run_upsert_stream(spark, src, tgt, ck, "id", "ts")
    got = sorted((r.id, r.status) for r in spark.read.format("delta").load(tgt).collect())
    assert got == [(1, "shipped"), (2, "new")]
