"""The course's practice data, loaded into Spark.

Module 01 teaches SQL on ``retail.sql`` with DuckDB. The PySpark lessons and exercises use the
same tables, so you can answer the same question in SQL and in PySpark and compare.
"""

from __future__ import annotations

import re
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession

SEED = Path(__file__).resolve().parents[2] / "modules/01_sql_for_data_engineering/data/retail.sql"
_TYPES = {"INTEGER": "int", "BIGINT": "bigint", "VARCHAR": "string", "DATE": "date",
          "TIMESTAMP": "timestamp", "BOOLEAN": "boolean", "DOUBLE": "double"}


def _spark_type(duck_type: str) -> str:
    m = re.fullmatch(r"DECIMAL\((\d+),(\d+)\)", duck_type)
    return f"decimal({m[1]},{m[2]})" if m else _TYPES[duck_type]


def retail(spark: SparkSession, views: bool = True) -> dict[str, DataFrame]:
    """Every table of ``retail.sql`` as a DataFrame, with the same column types.

    With ``views=True`` each table is also a temp view, so ``spark.sql("SELECT ... FROM orders")`` works.
    """
    import duckdb

    con = duckdb.connect()
    con.execute(SEED.read_text())
    tables = [r[0] for r in con.execute("SELECT table_name FROM information_schema.tables ORDER BY 1").fetchall()]
    out: dict[str, DataFrame] = {}
    for t in tables:
        cols = con.execute(f"DESCRIBE {t}").fetchall()
        schema = ", ".join(f"{name} {_spark_type(typ)}" for name, typ, *_ in cols)
        df = spark.createDataFrame(con.execute(f"SELECT * FROM {t}").fetchall(), schema)
        if views:
            df.createOrReplaceTempView(t)
        out[t] = df
    return out
