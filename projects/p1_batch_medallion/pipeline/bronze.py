"""Bronze: land raw Parquet files as-is in Delta, with lineage columns. Idempotent per file."""

from __future__ import annotations

import glob
import os

from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from .config import Config


def _processed_files(spark: SparkSession, cfg: Config) -> set[str]:
    if not DeltaTable.isDeltaTable(spark, cfg.bronze_manifest):
        return set()
    return {r.file_name for r in spark.read.format("delta").load(cfg.bronze_manifest).collect()}


def run(spark: SparkSession, cfg: Config) -> int:
    """Load every raw file not loaded before. Returns the number of files loaded."""
    files = sorted(glob.glob(os.path.join(cfg.raw_dir, "*.parquet")))
    done = _processed_files(spark, cfg)
    new = [f for f in files if os.path.basename(f) not in done]
    for path in new:
        name = os.path.basename(path)
        df = (
            spark.read.parquet(path)
            .withColumn("_source_file", F.lit(name))
            .withColumn("_ingested_at", F.current_timestamp())
        )
        # TLC files change column types between years; bronze keeps them and evolves the schema.
        df.write.format("delta").mode("append").option("mergeSchema", "true").save(cfg.bronze)
        # Record the file only after the data commit succeeded. A crash in between means the file is
        # reloaded next run; silver's MERGE on trip_id makes that harmless (at-least-once + idempotent).
        spark.createDataFrame([(name,)], "file_name string").withColumn("loaded_at", F.current_timestamp()) \
            .write.format("delta").mode("append").save(cfg.bronze_manifest)
    return len(new)
