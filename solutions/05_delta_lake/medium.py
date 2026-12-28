"""Reference solutions: module 05, medium."""

from __future__ import annotations

from delta.tables import DeltaTable  # noqa: F401
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F  # noqa: F401


def merge_latest(spark: SparkSession, path: str, updates: DataFrame, key: str, sequence_col: str) -> None:
    """Upsert ``updates`` into the table. The source can hold several rows per ``key``: only
    the one with the highest ``sequence_col`` counts. A target row is updated only when the
    incoming sequence is higher than the stored one, so a late batch cannot undo newer data.
    Source and target have the same columns."""
    w = Window.partitionBy(key).orderBy(F.desc(sequence_col))
    latest = updates.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")
    (
        DeltaTable.forPath(spark, path).alias("t")
        .merge(latest.alias("s"), f"t.{key} = s.{key}")
        .whenMatchedUpdateAll(condition=f"s.{sequence_col} > t.{sequence_col}")
        .whenNotMatchedInsertAll()
        .execute()
    )


def apply_cdc(spark: SparkSession, path: str, feed: DataFrame) -> None:
    """Target columns: id, name, seq. Feed columns: id, name, op ("I", "U" or "D"), seq.

    Apply the LAST change per id: "D" deletes the row, "I" and "U" insert or update it.
    A change older than or equal to the stored seq must be ignored. The op column is not stored."""
    w = Window.partitionBy("id").orderBy(F.desc("seq"))
    latest = feed.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")
    columns = {c: f"s.{c}" for c in ("id", "name", "seq")}
    (
        DeltaTable.forPath(spark, path).alias("t")
        .merge(latest.alias("s"), "t.id = s.id")
        .whenMatchedDelete(condition="s.op = 'D' AND s.seq > t.seq")
        .whenMatchedUpdate(condition="s.op <> 'D' AND s.seq > t.seq", set=columns)
        .whenNotMatchedInsert(condition="s.op <> 'D'", values=columns)
        .execute()
    )


def replace_day(df: DataFrame, path: str, day: str) -> None:
    """Table columns: day (string), amount. Replace only the rows of ``day`` with ``df``, so the
    job can be rerun. Other days do not change."""
    (df.write.format("delta").mode("overwrite")
       .option("replaceWhere", f"day = '{day}'").save(path))


def add_check(spark: SparkSession, path: str, name: str, condition: str) -> None:
    """Add a CHECK constraint, so that writes which break ``condition`` fail from now on."""
    spark.sql(f"ALTER TABLE delta.`{path}` ADD CONSTRAINT {name} CHECK ({condition})")


def create_clustered(spark: SparkSession, path: str, df: DataFrame, columns: list[str]) -> None:
    """Create a new Delta table at ``path`` with liquid clustering on ``columns`` and load ``df``
    into it. (SQL: CREATE TABLE ... USING delta CLUSTER BY (...).)"""
    cols = ", ".join(f"{name} {dtype}" for name, dtype in df.dtypes)
    spark.sql(f"CREATE TABLE delta.`{path}` ({cols}) USING delta CLUSTER BY ({', '.join(columns)})")
    df.write.format("delta").mode("append").save(path)
