"""Reference solutions for module 07 (Structured Streaming)."""

from __future__ import annotations

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F


def windowed_counts(events: DataFrame, window: str, watermark: str) -> DataFrame:
    return (
        events.withWatermark("event_time", watermark)
        .groupBy(F.window("event_time", window).alias("w"), "key")
        .agg(F.count("*").alias("n"))
        .select(F.col("w.start").alias("window_start"), F.col("w.end").alias("window_end"), "key", "n")
    )


def run_upsert_stream(spark: SparkSession, source_path, target_path, checkpoint, key, ts_col) -> None:
    def upsert_batch(batch: DataFrame, batch_id: int) -> None:
        latest = (
            batch.withColumn("_rn", F.row_number().over(Window.partitionBy(key).orderBy(F.col(ts_col).desc())))
            .where("_rn = 1")
            .drop("_rn")
        )
        (
            DeltaTable.forPath(batch.sparkSession, target_path).alias("t")
            .merge(latest.alias("s"), f"t.{key} = s.{key}")
            .whenMatchedUpdateAll(condition=f"s.{ts_col} > t.{ts_col}")
            .whenNotMatchedInsertAll()
            .execute()
        )

    (
        spark.readStream.format("delta").load(source_path)
        .writeStream.foreachBatch(upsert_batch)
        .option("checkpointLocation", checkpoint)
        .trigger(availableNow=True)
        .start()
        .awaitTermination()
    )
