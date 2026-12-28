"""Module 04 · easy PySpark exercises. Lessons 02 (DataFrame basics) and 03 (aggregations and joins).

Every function gets ``t``, a dict with the course tables as DataFrames (``t["orders"]``,
``t["customers"]``...; the same data as module 01's retail.sql) and returns a DataFrame.
Your result must match the reference exactly: column names, types that compare equal, rows and order.

Replace each ``raise NotImplementedError`` with your code, then run:
    uv run pytest modules/04_pyspark_foundations -k easy
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window  # noqa: F401
from pyspark.sql import functions as F  # noqa: F401

Tables = dict[str, DataFrame]


def colombian_customers(t: Tables) -> DataFrame:
    """Customers from Colombia (country 'CO').

    Columns: customer_id, full_name (the `name` column renamed), city. Order by customer_id.
    """
    raise NotImplementedError


def recent_completed_orders(t: Tables) -> DataFrame:
    """Completed orders placed on or after 2024-04-01.

    Columns: order_id, customer_id, order_ts. Order by order_ts.
    """
    raise NotImplementedError


def line_totals(t: Tables) -> DataFrame:
    """One row per order item with what the customer paid for that line.

    line_total = quantity * unit_price * (1 - discount), as a double rounded to 2 decimals.
    Columns: order_id, product_id, line_total. Order by order_id, product_id.
    """
    raise NotImplementedError


def email_status(t: Tables) -> DataFrame:
    """Every customer with a display email and a flag.

    Columns: customer_id, email (the email, or the text 'unknown' when it is NULL),
    has_email (boolean). Order by customer_id.
    """
    raise NotImplementedError


def price_bands(t: Tables) -> DataFrame:
    """Active products with a price band from their list price (unit_price):
    'budget' under 50, 'mid' from 50 up to (not including) 300, 'premium' from 300.

    Columns: product_id, name, band. Order by product_id.
    """
    raise NotImplementedError


def orders_per_status(t: Tables) -> DataFrame:
    """How many orders have each status.

    Columns: status, n_orders. Order by n_orders descending, then status.
    """
    raise NotImplementedError


def revenue_by_category(t: Tables) -> DataFrame:
    """Revenue per product category over COMPLETED orders only.

    revenue = sum of quantity * unit_price * (1 - discount) from order_items, as a double rounded
    to 2 decimals. Columns: category, revenue. Order by revenue descending.
    """
    raise NotImplementedError


def clean_refunds(t: Tables) -> DataFrame:
    """Parse raw_refunds without failing on bad values.

    amount: trim amount_text, remove thousands commas, cast to double; NULL when it can't be parsed.
    refunded_on: refunded_on as a date; NULL when it isn't a valid yyyy-MM-dd date.
    Columns: refund_id, order_id, amount, refunded_on. Order by refund_id.
    Hint: with ANSI mode on, cast() raises on 'N/A'. Look for try_cast.
    """
    raise NotImplementedError
