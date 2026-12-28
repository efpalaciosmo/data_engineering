from datetime import datetime, timedelta

import pytest


def make_trips(spark, rows):
    schema = (
        "VendorID long, tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp, "
        "PULocationID long, DOLocationID long, passenger_count double, trip_distance double, "
        "fare_amount double, tip_amount double, total_amount double, payment_type long"
    )
    return spark.createDataFrame(rows, schema)


def trip(day=1, hour=8, minutes=15, pu=100, do=200, fare=10.0, tip=2.0, total=13.0, dist=2.5, vendor=1):
    start = datetime(2024, 1, day, hour)
    return (vendor, start, start + timedelta(minutes=minutes), pu, do, 1.0, dist, fare, tip, total, 1)


@pytest.fixture
def p1_cfg(tmp_path):
    from projects.p1_batch_medallion.pipeline.config import Config

    (tmp_path / "raw").mkdir()
    return Config(raw_dir=str(tmp_path / "raw"), lake_dir=str(tmp_path / "lake"))
