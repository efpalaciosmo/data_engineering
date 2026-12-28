"""Module 04 · medium PySpark exercises. Lessons 03 (aggregations and joins) and 04 (windows).

Same rules as easy.py: each function gets ``t`` (the course tables as DataFrames) and returns a
DataFrame that must match the reference: column names, rows and order.

    uv run pytest modules/04_pyspark_foundations -k medium
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window  # noqa: F401
from pyspark.sql import functions as F  # noqa: F401

Tables = dict[str, DataFrame]


def order_totals(t: Tables) -> DataFrame:
    """One row per COMPLETED order that has items.

    Columns: order_id, customer_id, n_items (sum of quantity), total (sum of line totals as a
    double rounded to 2 decimals; line total = quantity * unit_price * (1 - discount)).
    Order by order_id.
    """
    raise NotImplementedError


def customers_without_orders(t: Tables) -> DataFrame:
    """Customers who never placed an order (any status). Use an anti join.

    Columns: customer_id, name. Order by customer_id.
    """
    raise NotImplementedError


def customer_summary(t: Tables) -> DataFrame:
    """EVERY customer with their completed orders and revenue.

    n_orders: number of completed orders (0 when none).
    revenue: sum of line totals over those orders, double rounded to 2 decimals (0.0 when none).
    Columns: customer_id, name, n_orders, revenue. Order by revenue descending, then customer_id.
    Trap: joining customers -> orders -> order_items and then counting orders counts items, not
    orders. Aggregate items per order first.
    """
    raise NotImplementedError


def top_product_per_category(t: Tables) -> DataFrame:
    """The best-selling product of each category by revenue over COMPLETED orders.
    On a tie, the product whose name comes first alphabetically wins.

    Columns: category, product (the product name), revenue (double, 2 decimals). Order by category.
    """
    raise NotImplementedError


def monthly_revenue_change(t: Tables) -> DataFrame:
    """Month-over-month revenue of COMPLETED orders.

    month: first day of the month of order_ts, as a date.
    revenue: sum of line totals that month, double rounded to 2 decimals.
    prev_revenue: revenue of the previous row (NULL for the first month).
    pct_change: 100 * (revenue - prev_revenue) / prev_revenue rounded to 1 decimal (NULL first).
    Columns: month, revenue, prev_revenue, pct_change. Order by month.
    """
    raise NotImplementedError


def latest_city(t: Tables) -> DataFrame:
    """The most recent city of each customer from customer_snapshots (latest snapshot_date wins).

    Columns: customer_id, city, snapshot_date. Order by customer_id.
    """
    raise NotImplementedError


def running_revenue(t: Tables) -> DataFrame:
    """For each customer, their completed orders in time order with a running total.

    order_total: sum of line totals of the order (double, 2 decimals).
    running_total: sum of order_total over this and all earlier orders of the same customer,
    rounded to 2 decimals.
    Columns: customer_id, order_id, order_ts, order_total, running_total.
    Order by customer_id, order_ts.
    """
    raise NotImplementedError


def status_by_month(t: Tables) -> DataFrame:
    """Pivot: number of orders per month and status.

    month: first day of the month of order_ts, as a date. Then one column per status, in this
    order: completed, cancelled, returned, holding the count (0 when there are none).
    Order by month. Hint: groupBy(...).pivot("status", [...]).count(), then fill the gaps.
    """
    raise NotImplementedError


def payment_mismatches(t: Tables) -> DataFrame:
    """Reconcile every order (any status) against payments.

    order_total: sum of line totals (double, 2 decimals; 0.0 when the order has no items).
    paid: sum of payments.amount for the order (0.0 when there are none), double, 2 decimals.
    diff = paid - order_total, rounded to 2 decimals.
    Keep only orders where the absolute diff is more than 0.01.
    Columns: order_id, status, order_total, paid, diff. Order by order_id.
    """
    raise NotImplementedError
