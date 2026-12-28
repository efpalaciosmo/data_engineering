"""Silver: typed, cleaned, deduplicated trips with a stable key; bad rows go to quarantine."""

from __future__ import annotations

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from .config import Config

RULES = {
    "non_negative_amount": "total_amount >= 0",
    "non_negative_distance": "trip_distance >= 0",
    "dropoff_after_pickup": "dropoff_ts >= pickup_ts",
    "reasonable_duration": "trip_minutes <= 24 * 60",
    "known_pickup_zone": "pickup_zone IS NOT NULL",
}

KEY_COLS = ["vendor_id", "pickup_ts", "dropoff_ts", "pickup_zone", "dropoff_zone", "total_amount"]


def standardize(bronze: DataFrame) -> DataFrame:
    return (
        bronze.select(
            F.col("VendorID").cast("int").alias("vendor_id"),
            F.col("tpep_pickup_datetime").cast("timestamp").alias("pickup_ts"),
            F.col("tpep_dropoff_datetime").cast("timestamp").alias("dropoff_ts"),
            F.col("PULocationID").cast("int").alias("pickup_zone"),
            F.col("DOLocationID").cast("int").alias("dropoff_zone"),
            F.col("passenger_count").cast("int").alias("passenger_count"),
            F.col("trip_distance").cast("double").alias("trip_distance"),
            F.col("fare_amount").cast("double").alias("fare_amount"),
            F.col("tip_amount").cast("double").alias("tip_amount"),
            F.col("total_amount").cast("double").alias("total_amount"),
            F.col("payment_type").cast("int").alias("payment_type"),
            "_source_file",
            "_ingested_at",
        )
        .withColumn("trip_minutes", (F.unix_timestamp("dropoff_ts") - F.unix_timestamp("pickup_ts")) / 60.0)
        .withColumn("pickup_date", F.to_date("pickup_ts"))
        # Deterministic surrogate key: same trip -> same id on every rerun.
        .withColumn("trip_id", F.sha2(F.concat_ws("|", *[F.col(c).cast("string") for c in KEY_COLS]), 256))
    )


def split_quality(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    checks = [F.when(~F.coalesce(F.expr(e), F.lit(False)), F.lit(n)) for n, e in RULES.items()]
    tagged = df.withColumn("failed_rules", F.filter(F.array(*checks), lambda x: x.isNotNull()))
    return (
        tagged.where(F.size("failed_rules") == 0).drop("failed_rules"),
        tagged.where(F.size("failed_rules") > 0),
    )


def dedup(df: DataFrame) -> DataFrame:
    w = Window.partitionBy("trip_id").orderBy(F.col("_ingested_at").desc())
    return df.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")


def run(spark: SparkSession, cfg: Config) -> dict[str, int]:
    std = standardize(spark.read.format("delta").load(cfg.bronze))
    valid, bad = split_quality(std)
    valid = dedup(valid)

    if DeltaTable.isDeltaTable(spark, cfg.silver):
        (
            DeltaTable.forPath(spark, cfg.silver).alias("t")
            .merge(valid.alias("s"), "t.trip_id = s.trip_id")
            .whenNotMatchedInsertAll()   # trips are immutable facts; corrections would need whenMatchedUpdate
            .execute()
        )
    else:
        valid.write.format("delta").partitionBy("pickup_date").save(cfg.silver)

    bad.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(cfg.quarantine)
    return {"valid": valid.count(), "quarantined": bad.count()}
    # Milestone 3/4: process only new bronze rows (CDF or streaming) instead of the full table.
