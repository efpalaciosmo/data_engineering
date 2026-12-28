"""Module 07 reference solutions: streaming pipelines."""

from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def sliding_revenue(events: DataFrame, window: str, slide: str) -> DataFrame:
    return (events.groupBy(F.window("event_time", window, slide).alias("w"))
            .agg(F.sum("amount").alias("revenue"))
            .select(F.col("w.start").alias("window_start"), F.col("w.end").alias("window_end"), "revenue"))


def user_sessions(events: DataFrame, gap: str) -> DataFrame:
    return (events.groupBy("user", F.session_window("event_time", gap).alias("w"))
            .agg(F.count("*").alias("events"))
            .select("user", F.col("w.start").alias("session_start"), F.col("w.end").alias("session_end"), "events"))


def running_counts(spark: SparkSession, source_dir: str, schema: str, column: str, query_name: str) -> DataFrame:
    query = (spark.readStream.schema(schema).json(source_dir).groupBy(column).count()
             .writeStream.format("memory").queryName(query_name).outputMode("complete")
             .trigger(availableNow=True).start())
    query.awaitTermination()
    return spark.table(query_name)


def enrich_sales(sales: DataFrame, products: DataFrame) -> DataFrame:
    return (sales.join(F.broadcast(products), "product_id", "left")
            .fillna("unknown", subset=["category"]))


def dedup_events(events: DataFrame, watermark: str) -> DataFrame:
    return events.withWatermark("event_time", watermark).dropDuplicatesWithinWatermark(["event_id"])


def match_payments(orders: DataFrame, payments: DataFrame, max_delay: str) -> DataFrame:
    o = orders.withWatermark("ordered_at", max_delay)
    p = payments.withWatermark("paid_at", max_delay)
    condition = F.expr(f"order_id = paid_order AND paid_at BETWEEN ordered_at AND ordered_at + INTERVAL {max_delay}")
    return o.join(p, condition).select("order_id", "ordered_at", "paid_at")


def route_orders(spark: SparkSession, source_dir: str, good_path: str, bad_path: str, checkpoint: str) -> None:
    def write(batch: DataFrame, batch_id: int) -> None:
        valid = F.col("order_id").isNotNull() & F.coalesce(F.col("amount") > 0, F.lit(False))
        for rows, path in ((batch.filter(valid), good_path), (batch.filter(~valid), bad_path)):
            (rows.write.format("delta").mode("append")
             .option("txnAppId", f"route-orders:{path}").option("txnVersion", batch_id).save(path))

    stream = spark.readStream.schema("order_id long, amount double").json(source_dir)
    query = (stream.writeStream.foreachBatch(write).option("checkpointLocation", checkpoint)
             .trigger(availableNow=True).start())
    query.awaitTermination()
