"""One place to build a local SparkSession that behaves like a tiny Databricks/Fabric cluster.

Why a factory? In production you never call ``SparkSession.builder`` all over your code:
the platform gives you ``spark``. Locally we emulate that with a single, configured entry point.
"""

from __future__ import annotations

import glob
import os
import time

from pyspark.sql import SparkSession

_KRISHIV_SERVER = None


def _krishiv_session() -> SparkSession:
    """Spark Connect client talking to Krishiv, a Rust engine running inside this Python process.

    Same ``pyspark`` code, no JVM: batch DataFrames and SQL start in well under a second.
    Krishiv has no streaming, RDDs or ``DeltaTable`` Python API, so modules 05-07 use the JVM engine.
    """
    global _KRISHIV_SERVER
    import krishiv  # optional: uv sync --extra krishiv

    # Timestamps are converted with the process time zone. Use UTC, like the JVM session below, so
    # results do not depend on where you are (in America/Bogota the reference solutions failed).
    os.environ["TZ"] = "UTC"
    if hasattr(time, "tzset"):
        time.tzset()
    if _KRISHIV_SERVER is None:
        # The default 1GB cap on a Python UDF worker is too small to even import pyarrow on some
        # machines (MemoryError on Fedora), so raise it.
        _KRISHIV_SERVER = krishiv.start_local({"krishiv.python.worker.memoryLimit": "4GB"})
    return SparkSession.builder.remote(_KRISHIV_SERVER.url).getOrCreate()


def stop_spark(spark: SparkSession) -> None:
    """Stop the session and, for Krishiv, the in-process server (client first, then server)."""
    global _KRISHIV_SERVER
    spark.stop()
    if _KRISHIV_SERVER is not None:
        _KRISHIV_SERVER.stop()
        _KRISHIV_SERVER = None


def engine() -> str:
    """``spark`` (default, JVM, full feature set) or ``krishiv`` (fast, batch only). Set ``DE_ENGINE``."""
    return os.environ.get("DE_ENGINE", "spark").lower()


def get_spark(app_name: str = "de-course", delta: bool = True, shuffle_partitions: int = 4) -> SparkSession:
    """Return a local SparkSession.

    - ``shuffle_partitions`` is small on purpose: the default (200) is tuned for clusters and
      makes tiny local jobs slow. You will revisit this knob in module 12.
    - Delta jars are resolved from Maven by ``delta-spark``. If you are offline (or behind a
      proxy that blocks Maven), download the two jars once and point ``DELTA_JARS_DIR`` at them.
    """
    if engine() == "krishiv":
        return _krishiv_session()
    builder = (
        SparkSession.builder.master(os.environ.get("SPARK_MASTER", "local[2]"))
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", str(shuffle_partitions))
        .config("spark.default.parallelism", str(shuffle_partitions))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "2g"))
    )
    if delta:
        builder = builder.config(
            "spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension"
        ).config(
            "spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        jars_dir = os.environ.get("DELTA_JARS_DIR")
        if jars_dir:
            jars = ",".join(sorted(glob.glob(os.path.join(jars_dir, "*.jar"))))
            builder = builder.config("spark.jars", jars)
        else:
            from delta import configure_spark_with_delta_pip

            builder = configure_spark_with_delta_pip(builder)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark
