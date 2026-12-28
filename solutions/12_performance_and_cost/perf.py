"""Reference solutions for module 12."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def _plan(df: DataFrame) -> str:
    try:
        return df._jdf.queryExecution().executedPlan().toString()
    except Exception:  # Spark Connect: no JVM handle
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            df.explain()
        return buf.getvalue()


def join_strategy(df: DataFrame) -> str:
    plan = _plan(df)
    for marker, name in (("BroadcastHashJoin", "broadcast_hash"), ("SortMergeJoin", "sort_merge"),
                         ("ShuffledHashJoin", "shuffle_hash")):
        if marker in plan:
            return name
    return "other"


def skew_report(df: DataFrame, key: str, top: int = 3) -> dict:
    counts = df.groupBy(key).count().cache()
    top_rows = counts.orderBy(F.col("count").desc(), F.col(key)).limit(top).collect()
    stats = counts.agg(F.max("count").alias("mx"), F.percentile_approx("count", 0.5).alias("med")).first()
    counts.unpersist()
    return {"top": [(r[key], r["count"]) for r in top_rows], "ratio": stats.mx / stats.med}


def salted_join(big: DataFrame, small: DataFrame, key: str, salt_buckets: int) -> DataFrame:
    salted_big = big.withColumn("_salt", (F.rand(seed=42) * salt_buckets).cast("int"))
    salts = F.explode(F.sequence(F.lit(0), F.lit(salt_buckets - 1)))
    salted_small = small.withColumn("_salt", salts)
    return salted_big.join(salted_small, [key, "_salt"]).drop("_salt")
    # In practice: try AQE skew join first; salt only the hot keys if possible.


def write_with_target_files(df: DataFrame, path: str, n_files: int) -> None:
    # repartition (full shuffle, even files) vs coalesce (no shuffle, can leave uneven files)
    df.repartition(n_files).write.mode("overwrite").parquet(path)
