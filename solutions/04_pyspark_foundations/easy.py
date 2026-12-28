"""Module 04 · easy PySpark exercises. Lessons 02 (DataFrame basics) and 03 (aggregations and joins).

Every function gets ``t``, a dict with the course tables as DataFrames (``t["orders"]``,
``t["customers"]``...; the same data as module 01's retail.sql) and returns a DataFrame.
Your result must match the reference exactly: column names, types that compare equal, rows and order.

Replace each ``raise NotImplementedError`` with your code, then run:
    uv run pytest modules/04_pyspark_foundations -k easy
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window  # noqa: F401
from pyspark.sql import functions as F

Tables = dict[str, DataFrame]


def colombian_customers(t: Tables) -> DataFrame:
    """Customers from Colombia (country 'CO').

    Columns: customer_id, full_name (the `name` column renamed), city. Order by customer_id.
    """
    return (
        t["customers"]
        .where(F.col("country") == "CO")
        .select("customer_id", F.col("name").alias("full_name"), "city")
        .orderBy("customer_id")
    )


def recent_completed_orders(t: Tables) -> DataFrame:
    """Completed orders placed on or after 2024-04-01.

    Columns: order_id, customer_id, order_ts. Order by order_ts.
    """
    return (
        t["orders"]
        .where((F.col("status") == "completed") & (F.col("order_ts") >= F.lit("2024-04-01").cast("timestamp")))
        .select("order_id", "customer_id", "order_ts")
        .orderBy("order_ts")
    )


def line_totals(t: Tables) -> DataFrame:
    """One row per order item with what the customer paid for that line.

    line_total = quantity * unit_price * (1 - discount), as a double rounded to 2 decimals.
    Columns: order_id, product_id, line_total. Order by order_id, product_id.
    """
    total = F.col("quantity") * F.col("unit_price") * (F.lit(1) - F.col("discount"))
    return (
        t["order_items"]
        .select("order_id", "product_id", F.round(total.cast("double"), 2).alias("line_total"))
        .orderBy("order_id", "product_id")
    )


def email_status(t: Tables) -> DataFrame:
    """Every customer with a display email and a flag.

    Columns: customer_id, email (the email, or the text 'unknown' when it is NULL),
    has_email (boolean). Order by customer_id.
    """
    return t["customers"].select(
        "customer_id",
        F.coalesce("email", F.lit("unknown")).alias("email"),
        F.col("email").isNotNull().alias("has_email"),
    ).orderBy("customer_id")


def price_bands(t: Tables) -> DataFrame:
    """Active products with a price band from their list price (unit_price):
    'budget' under 50, 'mid' from 50 up to (not including) 300, 'premium' from 300.

    Columns: product_id, name, band. Order by product_id.
    """
    band = (
        F.when(F.col("unit_price") < 50, "budget")
        .when(F.col("unit_price") < 300, "mid")
        .otherwise("premium")
    )
    return (
        t["products"]
        .where(F.col("is_active"))
        .select("product_id", "name", band.alias("band"))
        .orderBy("product_id")
    )


def orders_per_status(t: Tables) -> DataFrame:
    """How many orders have each status.

    Columns: status, n_orders. Order by n_orders descending, then status.
    """
    return (
        t["orders"].groupBy("status").agg(F.count("*").alias("n_orders"))
        .orderBy(F.desc("n_orders"), "status")
    )


def revenue_by_category(t: Tables) -> DataFrame:
    """Revenue per product category over COMPLETED orders only.

    revenue = sum of quantity * unit_price * (1 - discount) from order_items, as a double rounded
    to 2 decimals. Columns: category, revenue. Order by revenue descending.
    """
    items = t["order_items"].join(t["orders"].where(F.col("status") == "completed"), "order_id")
    revenue = F.sum(F.col("quantity") * F.col("unit_price") * (F.lit(1) - F.col("discount")))
    return (
        items.join(t["products"].select("product_id", "category"), "product_id")
        .groupBy("category")
        .agg(F.round(revenue.cast("double"), 2).alias("revenue"))
        .orderBy(F.desc("revenue"))
    )


def clean_refunds(t: Tables) -> DataFrame:
    """Parse raw_refunds without failing on bad values.

    amount: trim amount_text, remove thousands commas, cast to double; NULL when it can't be parsed.
    refunded_on: refunded_on as a date; NULL when it isn't a valid yyyy-MM-dd date.
    Columns: refund_id, order_id, amount, refunded_on. Order by refund_id.
    Hint: with ANSI mode on, cast() raises on 'N/A'. Look for try_cast.
    """
    amount = F.regexp_replace(F.trim("amount_text"), ",", "")
    return t["raw_refunds"].select(
        "refund_id",
        "order_id",
        amount.try_cast("double").alias("amount"),
        F.col("refunded_on").try_cast("date").alias("refunded_on"),
    ).orderBy("refund_id")
