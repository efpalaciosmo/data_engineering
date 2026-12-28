"""Reference solutions for module 05."""

from __future__ import annotations

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def upsert(spark: SparkSession, target_path: str, updates: DataFrame, key: str) -> None:
    if not DeltaTable.isDeltaTable(spark, target_path):
        updates.write.format("delta").save(target_path)
        return
    (
        DeltaTable.forPath(spark, target_path).alias("t")
        .merge(updates.alias("s"), f"t.{key} = s.{key}")
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )


def scd2_merge(spark, target_path, updates, key, tracked_cols, effective_col) -> None:
    new_rows = updates.select(
        key,
        *tracked_cols,
        F.col(effective_col).alias("valid_from"),
        F.lit(None).cast("timestamp").alias("valid_to"),
        F.lit(True).alias("is_current"),
    )
    if not DeltaTable.isDeltaTable(spark, target_path):
        new_rows.write.format("delta").save(target_path)
        return

    target = DeltaTable.forPath(spark, target_path)
    current = target.toDF().where("is_current")

    changed_cond = " OR ".join(f"NOT (u.{c} <=> t.{c})" for c in tracked_cols)
    # Keys whose tracked attributes changed: they need a SECOND staged row that will be inserted.
    changed = (
        updates.alias("u").join(current.alias("t"), F.col(f"u.{key}") == F.col(f"t.{key}"))
        .where(F.expr(changed_cond)).select("u.*")
    )
    key_type = dict(updates.dtypes)[key]
    staged = updates.withColumn("_merge_key", F.col(key)).unionByName(
        changed.withColumn("_merge_key", F.lit(None).cast(key_type))
    )

    differs = " OR ".join(f"NOT (t.{c} <=> s.{c})" for c in tracked_cols)
    insert_values = {key: f"s.{key}", **{c: f"s.{c}" for c in tracked_cols}}
    insert_values.update(
        {"valid_from": f"s.{effective_col}", "valid_to": "CAST(NULL AS TIMESTAMP)", "is_current": "true"}
    )
    (
        target.alias("t")
        .merge(staged.alias("s"), f"t.{key} = s._merge_key AND t.is_current")
        .whenMatchedUpdate(condition=differs, set={"is_current": "false", "valid_to": f"s.{effective_col}"})
        .whenNotMatchedInsert(values=insert_values)
        .execute()
    )
    # Unchanged keys: staged row matches, `differs` is false -> no-op. New keys: no match -> insert.
    # Changed keys: row 1 closes the current version, row 2 (merge_key NULL) inserts the new one.


def read_version(spark: SparkSession, path: str, version: int) -> DataFrame:
    return spark.read.format("delta").option("versionAsOf", version).load(path)


def enable_cdf(spark: SparkSession, path: str) -> None:
    spark.sql(f"ALTER TABLE delta.`{path}` SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")


def changes_between(spark: SparkSession, path: str, start_version: int, end_version: int) -> DataFrame:
    return (
        spark.read.format("delta")
        .option("readChangeFeed", "true")
        .option("startingVersion", start_version)
        .option("endingVersion", end_version)
        .load(path)
    )


def append_with_schema_evolution(df: DataFrame, path: str) -> None:
    df.write.format("delta").mode("append").option("mergeSchema", "true").save(path)


def _num_files(spark: SparkSession, path: str) -> int:
    return spark.sql(f"DESCRIBE DETAIL delta.`{path}`").select("numFiles").first()[0]


def compact(spark: SparkSession, path: str) -> tuple[int, int]:
    before = _num_files(spark, path)
    DeltaTable.forPath(spark, path).optimize().executeCompaction()  # SQL: OPTIMIZE delta.`path`
    return before, _num_files(spark, path)


def operations_history(spark: SparkSession, path: str) -> list[str]:
    hist = DeltaTable.forPath(spark, path).history().select("version", "operation").orderBy("version")
    return [r.operation for r in hist.collect()]


def gold_from_changes(spark: SparkSession, gold_path: str, changes: DataFrame) -> None:
    """Keep a gold total per city up to date from a change data feed (lesson 3).

    Gold columns: city, total (double). ``changes`` has city, amount, _change_type
    (insert, delete, update_preimage, update_postimage). Turn each change into a signed amount,
    sum per city and MERGE: add to existing cities, insert new ones. Do not reread the source table.
    """
    sign = F.when(F.col("_change_type").isin("insert", "update_postimage"), 1).otherwise(-1)
    deltas = changes.groupBy("city").agg(F.sum(sign * F.col("amount")).alias("total"))
    (
        DeltaTable.forPath(spark, gold_path).alias("t")
        .merge(deltas.alias("s"), "t.city = s.city")
        .whenMatchedUpdate(set={"total": "t.total + s.total"})
        .whenNotMatchedInsertAll()
        .execute()
    )
