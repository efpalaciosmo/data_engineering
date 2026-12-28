"""Gold: daily KPIs per pickup zone. Recomputes only dates present in the input."""

from __future__ import annotations

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import Config


def daily_zone_kpis(silver: DataFrame) -> DataFrame:
    return (
        silver.groupBy("pickup_date", "pickup_zone")
        .agg(
            F.count("*").alias("trips"),
            F.round(F.sum("total_amount"), 2).alias("revenue"),
            F.round(F.avg("trip_minutes"), 2).alias("avg_minutes"),
            F.round(F.sum("tip_amount") / F.nullif(F.sum("fare_amount"), F.lit(0.0)), 4).alias("tip_rate"),
        )
    )


def run(spark: SparkSession, cfg: Config) -> int:
    silver = spark.read.format("delta").load(cfg.silver)
    kpis = daily_zone_kpis(silver)
    if not DeltaTable.isDeltaTable(spark, cfg.gold):
        kpis.write.format("delta").save(cfg.gold)
    else:
        dates = [r.pickup_date for r in kpis.select("pickup_date").distinct().collect()]
        if dates:
            cond = "pickup_date IN ({})".format(", ".join(f"DATE'{d}'" for d in dates))
            kpis.write.format("delta").mode("overwrite").option("replaceWhere", cond).save(cfg.gold)
    return spark.read.format("delta").load(cfg.gold).count()
