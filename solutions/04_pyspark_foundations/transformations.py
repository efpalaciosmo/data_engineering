"""Reference solutions for module 04."""

from __future__ import annotations

import re

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F


def word_count_rdd(spark: SparkSession, lines: list[str]) -> list[tuple[str, int]]:
    splitter = re.compile(r"[^a-z]+")
    counts = (
        spark.sparkContext.parallelize(lines)
        .flatMap(lambda line: splitter.split(line.lower()))   # map: line -> words
        .filter(lambda w: w != "")
        .map(lambda w: (w, 1))                                 # emit (k, v)
        .reduceByKey(lambda a, b: a + b)                       # shuffle + reduce (with map-side combine)
    )
    return sorted(counts.collect(), key=lambda kv: (-kv[1], kv[0]))


def word_count_df(df: DataFrame) -> DataFrame:
    words = df.select(F.explode(F.split(F.lower("line"), "[^a-z]+")).alias("word")).where(F.col("word") != "")
    return words.groupBy("word").count().orderBy(F.desc("count"), "word")


def clean_orders(df: DataFrame) -> DataFrame:
    typed = df.select(
        # Spark 4 runs in ANSI mode by default: cast() FAILS on bad input; try_cast() returns NULL.
        F.trim("order_id").try_cast("long").alias("order_id"),
        F.trim("customer_id").try_cast("long").alias("customer_id"),
        F.trim("amount").try_cast("double").alias("amount"),
        F.upper(F.trim("currency")).alias("currency"),
        F.to_timestamp(F.trim("updated_at"), "yyyy-MM-dd HH:mm:ss").alias("updated_at"),
    ).where(F.col("order_id").isNotNull())
    w = Window.partitionBy("order_id").orderBy(F.desc("updated_at"), F.desc("amount"))
    return typed.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")


def top_n_per_group(df: DataFrame, group_col: str, order_col: str, n: int) -> DataFrame:
    w = Window.partitionBy(group_col).orderBy(F.desc(order_col))
    return df.withColumn("_rn", F.row_number().over(w)).where(F.col("_rn") <= n).drop("_rn")


def explode_order_items(df: DataFrame) -> DataFrame:
    # explode drops orders with empty/null arrays; explode_outer would keep them with nulls.
    return (
        df.select("order_id", F.col("customer.id").alias("customer_id"), F.explode("items").alias("item"))
        .select(
            "order_id",
            "customer_id",
            F.col("item.sku").alias("sku"),
            F.col("item.qty").alias("qty"),
            F.col("item.price").alias("price"),
            (F.col("item.qty") * F.col("item.price")).alias("line_total"),
        )
    )


def customer_ltv(customers: DataFrame, orders: DataFrame) -> DataFrame:
    # Aggregate BEFORE joining: the join then has at most one row per customer on each side.
    per_customer = orders.groupBy("customer_id").agg(
        F.count("*").alias("n_orders"), F.sum("amount").alias("total_amount")
    )
    return customers.join(per_customer, "customer_id", "left").select(
        "customer_id",
        "name",
        F.coalesce("n_orders", F.lit(0)).cast("long").alias("n_orders"),
        F.coalesce("total_amount", F.lit(0.0)).cast("double").alias("total_amount"),
    )


def matrix_vector(matrix: DataFrame, vector: DataFrame) -> DataFrame:
    m = matrix.alias("m")
    v = vector.alias("v")
    return (
        m.join(v, F.col("m.j") == F.col("v.j"))                        # "map": pair m_ij with v_j
        .select(F.col("m.i").alias("i"), (F.col("m.value") * F.col("v.value")).alias("p"))
        .groupBy("i").agg(F.sum("p").alias("value"))                  # "reduce" by row i
        .orderBy("i")
    )
