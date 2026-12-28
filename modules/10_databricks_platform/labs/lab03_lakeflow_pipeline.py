# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 03 · Lakeflow Spark Declarative Pipeline
# MAGIC Create it from **Jobs & Pipelines → Create → ETL pipeline**, add this file as source code,
# MAGIC set the default catalog `workspace` and schema `silver`, and set the configuration key
# MAGIC `landing_path` to `/Volumes/workspace/bronze/landing/orders`. (Free Edition allows one
# MAGIC active pipeline of each type.) This file is not meant to run as a normal notebook.

# COMMAND ----------

from pyspark import pipelines as dp
from pyspark.sql import functions as F

LANDING = spark.conf.get("landing_path")


@dp.table(comment="Raw orders, one row per input record, ingested with Auto Loader")
def orders_bronze():
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaHints", "amount DOUBLE, created_at TIMESTAMP")
        .load(LANDING)
        .select("*", F.col("_metadata.file_path").alias("_source_file"))
    )


@dp.table(comment="Clean orders")
@dp.expect_or_drop("valid_order_id", "order_id IS NOT NULL")
@dp.expect_or_drop("positive_amount", "amount > 0")
@dp.expect("known_currency", "currency IN ('COP', 'USD')")  # warn only
def orders_silver():
    return (
        spark.readStream.table("orders_bronze")
        .where("_rescued_data IS NULL")
        .select("order_id", "customer_id", "amount", "currency", "created_at")
    )


@dp.materialized_view(comment="Revenue per customer and currency")
def customer_revenue_gold():
    return (
        spark.read.table("orders_silver")
        .groupBy("customer_id", "currency")
        .agg(F.count("*").alias("orders"), F.round(F.sum("amount"), 2).alias("revenue"))
    )


# --- CDC example: customers change feed -> SCD type 2 dimension --------------------------
# TODO 1: create a volume folder `customers_cdc` with JSON records like
#   {"customer_id": 1, "name": "...", "city": "...", "op": "U", "seq": 12}
# TODO 2: uncomment and complete the flow below so `dim_customer` keeps full history.
#
# @dp.view
# def customers_cdc():
#     return spark.readStream.format("cloudFiles").option("cloudFiles.format", "json").load(...)
#
# dp.create_streaming_table("dim_customer")
# dp.create_auto_cdc_flow(
#     target="dim_customer",
#     source="customers_cdc",
#     keys=[...],
#     sequence_by=...,
#     apply_as_deletes=...,
#     except_column_list=[...],
#     stored_as_scd_type=...,
# )
#
# TODO 3: after an update, open the pipeline's data quality tab: how many rows did each expectation drop?
