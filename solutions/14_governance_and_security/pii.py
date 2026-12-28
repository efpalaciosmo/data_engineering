"""Module 14 reference solutions: protecting personal data."""

from __future__ import annotations

import hashlib
import hmac

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

NOT_DEFINED = "No definido"


def _present(column: str):
    c = F.col(column)
    return c.isNotNull() & (F.trim(c) != "") & (c != NOT_DEFINED)


def mask_accounts(df: DataFrame, column: str = "n_mero_de_cuenta", keep: int = 4) -> DataFrame:
    tail = F.when(F.length(column) > keep, F.expr(f"right(`{column}`, {int(keep)})")).otherwise(F.lit(""))
    return df.withColumn(column, F.when(_present(column), F.concat(F.lit("XXXXXX"), tail)))


def pseudonymize(df: DataFrame, column: str, key: str) -> DataFrame:
    secret = key.encode()

    def token(value: str | None) -> str | None:
        if value is None or value == NOT_DEFINED:
            return None
        normal = "".join(ch for ch in value if ch.isalnum()).upper()
        return hmac.new(secret, normal.encode(), hashlib.sha256).hexdigest() if normal else None

    return df.withColumn(f"{column}_token", F.udf(token, "string")(F.col(column))).drop(column)


def rare_groups(df: DataFrame, quasi_identifiers: list[str], k: int) -> DataFrame:
    return df.groupBy(*quasi_identifiers).count().where(F.col("count") < k)


def erase_person(
    tables: dict[str, DataFrame], id_column: str, person_id: str
) -> tuple[dict[str, DataFrame], dict[str, int]]:
    out, removed = {}, {}
    for name, df in tables.items():
        if id_column not in df.columns:
            out[name], removed[name] = df, 0
            continue
        is_person = F.coalesce(F.col(id_column) == person_id, F.lit(False))
        removed[name] = df.where(is_person).count()
        out[name] = df.where(~is_person)
    return out, removed
