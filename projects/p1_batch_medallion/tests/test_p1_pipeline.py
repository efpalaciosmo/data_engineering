import pytest

from projects.p1_batch_medallion.pipeline import bronze, gold, silver
from projects.p1_batch_medallion.tests.conftest import make_trips, trip

pytestmark = [pytest.mark.spark, pytest.mark.delta, pytest.mark.jvm]


def test_silver_rules_and_dedup(spark):
    raw = make_trips(spark, [trip(), trip(), trip(total=-5.0), trip(minutes=-10), trip(pu=None)])
    raw = raw.selectExpr("*", "'f.parquet' AS _source_file", "current_timestamp() AS _ingested_at")
    std = silver.standardize(raw)
    valid, bad = silver.split_quality(std)
    assert silver.dedup(valid).count() == 1
    reasons = sorted(tuple(r.failed_rules) for r in bad.collect())
    assert reasons == [("dropoff_after_pickup",), ("known_pickup_zone",), ("non_negative_amount",)]


def test_gold_kpis(spark):
    from pyspark.sql import functions as F

    s = make_trips(spark, [trip(fare=10.0, tip=2.0, total=13.0), trip(fare=30.0, tip=3.0, total=35.0, minutes=45), trip(day=2)])
    std = silver.standardize(s.withColumn("_source_file", F.lit("x")).withColumn("_ingested_at", F.current_timestamp()))
    row = gold.daily_zone_kpis(std).where("pickup_date = '2024-01-01'").first()
    assert (row.trips, row.revenue, row.avg_minutes, row.tip_rate) == (2, 48.0, 30.0, 0.125)


def test_end_to_end_idempotent(spark, p1_cfg, tmp_path):
    make_trips(spark, [trip(), trip(day=2), trip(total=-1.0)]).write.parquet(f"{p1_cfg.raw_dir}/m1.parquet")

    def run_all():
        bronze.run(spark, p1_cfg)
        silver.run(spark, p1_cfg)
        gold.run(spark, p1_cfg)

    run_all()
    run_all()  # rerun: nothing new
    s = spark.read.format("delta").load(p1_cfg.silver)
    g = spark.read.format("delta").load(p1_cfg.gold)
    assert s.count() == 2 and s.select("trip_id").distinct().count() == 2
    assert g.agg({"revenue": "sum"}).first()[0] == pytest.approx(26.0)

    # a new file with one duplicate trip and one new trip
    make_trips(spark, [trip(), trip(day=3)]).write.parquet(f"{p1_cfg.raw_dir}/m2.parquet")
    run_all()
    assert spark.read.format("delta").load(p1_cfg.silver).count() == 3
    assert sorted(r.pickup_date.day for r in spark.read.format("delta").load(p1_cfg.gold).collect()) == [1, 2, 3]
