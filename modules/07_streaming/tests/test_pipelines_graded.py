import json
from datetime import datetime

import pytest

from de_course.exercises import load

pytestmark = [pytest.mark.spark, pytest.mark.delta, pytest.mark.jvm]
m = load("07_streaming", "pipelines.py")


def at(minute):
    return datetime(2027, 1, 5, 10, minute)


def land(folder, name, rows):
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.json").write_text("\n".join(json.dumps(r) for r in rows))


def stream_of(spark, folder, schema):
    return spark.readStream.schema(schema).json(str(folder))


def drain(spark, df, tmp_path, name):
    query = (df.writeStream.format("delta").option("checkpointLocation", str(tmp_path / f"ck_{name}"))
             .trigger(availableNow=True).start(str(tmp_path / name)))
    query.awaitTermination()
    return spark.read.format("delta").load(str(tmp_path / name))


def test_sliding_revenue(spark):
    events = spark.createDataFrame([(at(1), 10.0), (at(7), 5.0)], "event_time timestamp, amount double")
    out = m.sliding_revenue(events, "10 minutes", "5 minutes")
    got = sorted((r.window_start.minute, r.window_end.minute, r.revenue) for r in out.collect())
    assert got == [(0, 10, 15.0), (5, 15, 5.0), (55, 5, 10.0)]


def test_user_sessions(spark):
    events = spark.createDataFrame(
        [("ana", at(1)), ("ana", at(4)), ("ana", at(20)), ("luis", at(2))], "user string, event_time timestamp")
    out = m.user_sessions(events, "5 minutes")
    got = sorted((r.user, r.session_start.minute, r.session_end.minute, r.events) for r in out.collect())
    assert got == [("ana", 1, 9, 2), ("ana", 20, 25, 1), ("luis", 2, 7, 1)]


def test_running_counts(spark, tmp_path):
    src = tmp_path / "src"
    land(src, "a", [{"city": "Cali"}, {"city": "Bogota"}, {"city": "Cali"}])
    out = m.running_counts(spark, str(src), "city string", "city", "test_running_counts")
    assert sorted((r.city, r["count"]) for r in out.collect()) == [("Bogota", 1), ("Cali", 2)]


def test_enrich_sales(spark, tmp_path):
    src = tmp_path / "src"
    land(src, "a", [{"product_id": 1, "qty": 2}, {"product_id": 9, "qty": 4}])
    products = spark.createDataFrame([(1, "Books")], "product_id long, category string")
    out = m.enrich_sales(stream_of(spark, src, "product_id long, qty long"), products)
    assert out.isStreaming
    got = sorted((r.product_id, r.qty, r.category) for r in drain(spark, out, tmp_path, "out").collect())
    assert got == [(1, 2, "Books"), (9, 4, "unknown")]


def test_dedup_events(spark, tmp_path):
    src = tmp_path / "src"
    row = {"event_id": "e1", "event_time": "2027-01-05T10:00:00Z"}
    land(src, "a", [row, row, {"event_id": "e2", "event_time": "2027-01-05T10:01:00Z"}])
    events = stream_of(spark, src, "event_id string, event_time timestamp")
    out = drain(spark, m.dedup_events(events, "10 minutes"), tmp_path, "out")
    assert sorted(r.event_id for r in out.collect()) == ["e1", "e2"]


def test_match_payments(spark, tmp_path):
    land(tmp_path / "o", "a", [{"order_id": 1, "ordered_at": "2027-01-05T10:00:00Z"},
                               {"order_id": 2, "ordered_at": "2027-01-05T10:05:00Z"},
                               {"order_id": 3, "ordered_at": "2027-01-05T10:06:00Z"}])
    land(tmp_path / "p", "a", [{"paid_order": 1, "paid_at": "2027-01-05T10:04:00Z"},
                               {"paid_order": 2, "paid_at": "2027-01-05T11:00:00Z"},
                               {"paid_order": 3, "paid_at": "2027-01-05T10:00:00Z"}])
    orders = stream_of(spark, tmp_path / "o", "order_id long, ordered_at timestamp")
    payments = stream_of(spark, tmp_path / "p", "paid_order long, paid_at timestamp")
    out = drain(spark, m.match_payments(orders, payments, "15 MINUTES"), tmp_path, "out")
    assert out.columns == ["order_id", "ordered_at", "paid_at"]
    assert [r.order_id for r in out.collect()] == [1]


def test_route_orders(spark, tmp_path):
    src, good, bad, ck = tmp_path / "src", str(tmp_path / "good"), str(tmp_path / "bad"), str(tmp_path / "ck")
    land(src, "a", [{"order_id": 1, "amount": 5.0}, {"order_id": 2, "amount": -1.0}, {"order_id": 3}, {"amount": 2.0}])
    m.route_orders(spark, str(src), good, bad, ck)
    land(src, "b", [{"order_id": 4, "amount": 9.0}])
    m.route_orders(spark, str(src), good, bad, ck)
    m.route_orders(spark, str(src), good, bad, ck)  # nothing new
    read = spark.read.format("delta")
    assert sorted(r.order_id for r in read.load(good).collect()) == [1, 4]
    assert read.load(bad).count() == 3
