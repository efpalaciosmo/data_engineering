"""Reference solutions for module 06."""

from __future__ import annotations

import sqlite3
from typing import Any

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import StructType


def ingest_new_files(spark, source_dir, target_path, checkpoint_dir, schema: StructType) -> int:
    stream = (
        spark.readStream.schema(schema)
        .option("maxFilesPerTrigger", 1000)
        .json(source_dir)
        .select("*", F.current_timestamp().alias("_ingested_at"), F.col("_metadata.file_path").alias("_source_file"))
    )
    query = (
        stream.writeStream.format("delta")
        .option("checkpointLocation", checkpoint_dir)
        .outputMode("append")
        .trigger(availableNow=True)
        .start(target_path)
    )
    query.awaitTermination()
    return spark.read.format("delta").load(target_path).count()
    # Databricks equivalent: spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")
    #   .option("cloudFiles.schemaLocation", ...).load(source_dir)


def extract_incremental(conn: sqlite3.Connection, table: str, watermark_col: str, last_watermark: Any | None):
    conn.row_factory = sqlite3.Row
    # Identifiers cannot be bound as parameters; in real code validate them against an allow-list.
    if last_watermark is None:
        cur = conn.execute(f"SELECT * FROM {table} ORDER BY {watermark_col}")
    else:
        cur = conn.execute(
            f"SELECT * FROM {table} WHERE {watermark_col} > ? ORDER BY {watermark_col}", (last_watermark,)
        )
    rows = [dict(r) for r in cur.fetchall()]
    new_wm = rows[-1][watermark_col] if rows else last_watermark
    return rows, new_wm


def apply_cdc(spark: SparkSession, target_path: str, changes: DataFrame, key: str, seq_col: str) -> None:
    latest = (
        changes.withColumn("_rn", F.row_number().over(Window.partitionBy(key).orderBy(F.col(seq_col).desc())))
        .where("_rn = 1")
        .drop("_rn")
    )
    data_cols = [c for c in latest.columns if c != "op"]
    (
        DeltaTable.forPath(spark, target_path).alias("t")
        .merge(latest.alias("s"), f"t.{key} = s.{key}")
        .whenMatchedDelete(condition=f"s.op = 'D' AND s.{seq_col} > t.{seq_col}")
        .whenMatchedUpdate(
            condition=f"s.op <> 'D' AND s.{seq_col} > t.{seq_col}",
            set={c: f"s.{c}" for c in data_cols},
        )
        .whenNotMatchedInsert(condition="s.op <> 'D'", values={c: f"s.{c}" for c in data_cols})
        .execute()
    )
