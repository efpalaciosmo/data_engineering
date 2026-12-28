"""Module 14 exercises: protecting personal data.

The column names match the public contracts dataset (``secop``), which holds real people's data.
The tests use invented values. Nothing here should print or save a real one.
"""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F  # noqa: F401

NOT_DEFINED = "No definido"  # how the source writes a missing value


def mask_accounts(df: DataFrame, column: str = "n_mero_de_cuenta", keep: int = 4) -> DataFrame:
    """Replace the column: 'XXXXXX' followed by the last ``keep`` characters.

    Null, empty and ``No definido`` become null. A value of ``keep`` characters or fewer becomes
    'XXXXXX' alone (showing all of a short number is not masking it)."""
    raise NotImplementedError


def pseudonymize(df: DataFrame, column: str, key: str) -> DataFrame:
    """Replace ``column`` with ``<column>_token``: HMAC-SHA256 (hex, 64 characters) of the value.

    Normalise first: keep only letters and digits, uppercase ('1.020.304-5' and '10203045' are the
    same document). Null, empty and ``No definido`` give a null token. The key is an argument so it
    never lives in the code. (Spark has no hmac function: write a UDF, or build HMAC from ``sha2``.)"""
    raise NotImplementedError


def rare_groups(df: DataFrame, quasi_identifiers: list[str], k: int) -> DataFrame:
    """The combinations of ``quasi_identifiers`` that appear fewer than ``k`` times, with a ``count``
    column. An empty result means the data is k-anonymous for those columns."""
    raise NotImplementedError


def erase_person(
    tables: dict[str, DataFrame], id_column: str, person_id: str
) -> tuple[dict[str, DataFrame], dict[str, int]]:
    """Remove every row of the person from every table that has ``id_column``.

    Return (new tables, {table name: rows removed}) with an entry for every input table (0 when the
    table has no such column). Rows whose id is null must be kept."""
    raise NotImplementedError
