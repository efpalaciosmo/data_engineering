# Fabric notebook source: paste into a notebook whose default lakehouse is lh_bronze.
# Cross-lakehouse writes use the 3-part name workspace.lakehouse.table or an abfss path.
from pyspark.sql import functions as F

RAW = "Files/raw/nyc_taxi/"
SILVER = "lh_silver.silver_trips"     # requires lh_silver in the same workspace
GOLD = "lh_gold.gold_daily_zone"

raw = spark.read.parquet(RAW)

silver = (
    raw.select(
        F.col("tpep_pickup_datetime").alias("pickup_ts"),
        F.col("tpep_dropoff_datetime").alias("dropoff_ts"),
        F.col("PULocationID").alias("pickup_zone"),
        F.col("DOLocationID").alias("dropoff_zone"),
        "passenger_count", "trip_distance", "fare_amount", "tip_amount", "total_amount",
    )
    .where("total_amount >= 0 AND trip_distance >= 0 AND dropoff_ts >= pickup_ts")
    .withColumn("trip_minutes", (F.unix_timestamp("dropoff_ts") - F.unix_timestamp("pickup_ts")) / 60)
    .withColumn("pickup_date", F.to_date("pickup_ts"))
    .dropDuplicates(["pickup_ts", "dropoff_ts", "pickup_zone", "dropoff_zone", "total_amount"])
)
silver.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(SILVER)

gold = (
    spark.table(SILVER)
    .groupBy("pickup_date", "pickup_zone")
    .agg(F.count("*").alias("trips"), F.round(F.sum("total_amount"), 2).alias("revenue"),
         F.round(F.avg("trip_minutes"), 1).alias("avg_minutes"))
)
gold.write.mode("overwrite").saveAsTable(GOLD)

display(spark.table(GOLD).orderBy(F.desc("revenue")).limit(10))

# TODO: replace the overwrite of silver with an incremental MERGE keyed on a trip hash,
#       and read only new files (module 06). Use notebookutils.fs.ls to list Files/.
