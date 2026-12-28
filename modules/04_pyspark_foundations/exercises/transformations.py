"""Module 04 exercises: PySpark foundations. Use pyspark.sql.functions (F) and Window."""

from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession, Window  # noqa: F401
from pyspark.sql import functions as F  # noqa: F401


def word_count_rdd(spark: SparkSession, lines: list[str]) -> list[tuple[str, int]]:
    """MapReduce word count with the RDD API.

    Lowercase, split on any run of non-letters (regex [^a-z]+), ignore empty tokens.
    Return a Python list of (word, count) sorted by count desc, then word asc.
    Use: spark.sparkContext.parallelize -> flatMap -> map -> reduceByKey.
    """
    raise NotImplementedError


def word_count_df(df: DataFrame) -> DataFrame:
    """Same as above with the DataFrame API. Input has a string column ``line``.
    Output columns: word, count (long), ordered by count desc, word asc."""
    raise NotImplementedError


def clean_orders(df: DataFrame) -> DataFrame:
    """Input: all-string columns order_id, customer_id, amount, currency, updated_at
    (values may have surrounding spaces).

    Output columns and types:
      order_id long, customer_id long, amount double, currency string (trimmed, UPPER),
      updated_at timestamp (input format 'yyyy-MM-dd HH:mm:ss')
    Rules: drop rows whose order_id is null after casting; keep only the latest updated_at
    per order_id.
    """
    raise NotImplementedError


def top_n_per_group(df: DataFrame, group_col: str, order_col: str, n: int) -> DataFrame:
    """Keep the n rows with the highest ``order_col`` per ``group_col``. Keep the input columns only."""
    raise NotImplementedError


def explode_order_items(df: DataFrame) -> DataFrame:
    """Input schema:
      order_id long,
      customer struct<id: long, name: string>,
      items array<struct<sku: string, qty: int, price: double>>
    Output: one row per item with columns
      order_id, customer_id, sku, qty, price, line_total (= qty * price)
    Orders with an empty items array produce no rows.
    """
    raise NotImplementedError


def customer_ltv(customers: DataFrame, orders: DataFrame) -> DataFrame:
    """customers(customer_id, name), orders(order_id, customer_id, amount).
    Output: customer_id, name, n_orders (long), total_amount (double) for EVERY customer;
    customers without orders get n_orders = 0 and total_amount = 0.0.
    Orders of unknown customers are ignored.
    """
    raise NotImplementedError


def matrix_vector(matrix: DataFrame, vector: DataFrame) -> DataFrame:
    """Sparse matrix-vector product (MMDS 2.3.1).
    matrix(i long, j long, value double) holds the non-zero entries m_ij;
    vector(j long, value double) holds v_j.
    Output (i, value) with x_i = sum_j m_ij * v_j, only for rows i that have at least one
    non-zero entry, ordered by i.
    """
    raise NotImplementedError
