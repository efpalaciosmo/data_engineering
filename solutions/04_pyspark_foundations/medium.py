"""Module 04 · medium PySpark exercises. Lessons 03 (aggregations and joins) and 04 (windows).

Same rules as easy.py: each function gets ``t`` (the course tables as DataFrames) and returns a
DataFrame that must match the reference: column names, rows and order.

    uv run pytest modules/04_pyspark_foundations -k medium
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

Tables = dict[str, DataFrame]


def _line_total():
    return F.col("quantity") * F.col("unit_price") * (F.lit(1) - F.col("discount"))


def order_totals(t: Tables) -> DataFrame:
    """One row per COMPLETED order that has items.

    Columns: order_id, customer_id, n_items (sum of quantity), total (sum of line totals as a
    double rounded to 2 decimals; line total = quantity * unit_price * (1 - discount)).
    Order by order_id.
    """
    totals = t["order_items"].groupBy("order_id").agg(
        F.sum("quantity").alias("n_items"),
        F.round(F.sum(_line_total()).cast("double"), 2).alias("total"),
    )
    return (
        t["orders"].where(F.col("status") == "completed")
        .join(totals, "order_id")
        .select("order_id", "customer_id", "n_items", "total")
        .orderBy("order_id")
    )


def customers_without_orders(t: Tables) -> DataFrame:
    """Customers who never placed an order (any status). Use an anti join.

    Columns: customer_id, name. Order by customer_id.
    """
    return (
        t["customers"].join(t["orders"], "customer_id", "left_anti")
        .select("customer_id", "name")
        .orderBy("customer_id")
    )


def customer_summary(t: Tables) -> DataFrame:
    """EVERY customer with their completed orders and revenue.

    n_orders: number of completed orders (0 when none).
    revenue: sum of line totals over those orders, double rounded to 2 decimals (0.0 when none).
    Columns: customer_id, name, n_orders, revenue. Order by revenue descending, then customer_id.
    Trap: joining customers -> orders -> order_items and then counting orders counts items, not
    orders. Aggregate items per order first.
    """
    per_order = t["order_items"].groupBy("order_id").agg(F.sum(_line_total()).alias("order_total"))
    per_customer = (
        t["orders"].where(F.col("status") == "completed")
        .join(per_order, "order_id", "left")
        .groupBy("customer_id")
        .agg(F.count("order_id").alias("n_orders"), F.sum("order_total").alias("revenue"))
    )
    return (
        t["customers"].join(per_customer, "customer_id", "left")
        .select(
            "customer_id",
            "name",
            F.coalesce("n_orders", F.lit(0)).alias("n_orders"),
            F.round(F.coalesce(F.col("revenue").cast("double"), F.lit(0.0)), 2).alias("revenue"),
        )
        .orderBy(F.desc("revenue"), "customer_id")
    )


def top_product_per_category(t: Tables) -> DataFrame:
    """The best-selling product of each category by revenue over COMPLETED orders.
    On a tie, the product whose name comes first alphabetically wins.

    Columns: category, product (the product name), revenue (double, 2 decimals). Order by category.
    """
    sales = (
        t["order_items"]
        .join(t["orders"].where(F.col("status") == "completed"), "order_id")
        .join(t["products"].select("product_id", F.col("name").alias("product"), "category"), "product_id")
        .groupBy("category", "product")
        .agg(F.round(F.sum(_line_total()).cast("double"), 2).alias("revenue"))
    )
    w = Window.partitionBy("category").orderBy(F.desc("revenue"), "product")
    return (
        sales.withColumn("rn", F.row_number().over(w))
        .where("rn = 1")
        .select("category", "product", "revenue")
        .orderBy("category")
    )


def monthly_revenue_change(t: Tables) -> DataFrame:
    """Month-over-month revenue of COMPLETED orders.

    month: first day of the month of order_ts, as a date.
    revenue: sum of line totals that month, double rounded to 2 decimals.
    prev_revenue: revenue of the previous row (NULL for the first month).
    pct_change: 100 * (revenue - prev_revenue) / prev_revenue rounded to 1 decimal (NULL first).
    Columns: month, revenue, prev_revenue, pct_change. Order by month.
    """
    monthly = (
        t["orders"].where(F.col("status") == "completed")
        .join(t["order_items"], "order_id")
        .groupBy(F.trunc(F.col("order_ts").cast("date"), "month").alias("month"))
        .agg(F.round(F.sum(_line_total()).cast("double"), 2).alias("revenue"))
    )
    w = Window.orderBy("month")
    prev = F.lag("revenue").over(w)
    return (
        monthly.withColumn("prev_revenue", prev)
        .withColumn("pct_change", F.round(100 * (F.col("revenue") - F.col("prev_revenue")) / F.col("prev_revenue"), 1))
        .orderBy("month")
    )


def latest_city(t: Tables) -> DataFrame:
    """The most recent city of each customer from customer_snapshots (latest snapshot_date wins).

    Columns: customer_id, city, snapshot_date. Order by customer_id.
    """
    w = Window.partitionBy("customer_id").orderBy(F.desc("snapshot_date"))
    return (
        t["customer_snapshots"].withColumn("rn", F.row_number().over(w))
        .where("rn = 1")
        .select("customer_id", "city", "snapshot_date")
        .orderBy("customer_id")
    )


def running_revenue(t: Tables) -> DataFrame:
    """For each customer, their completed orders in time order with a running total.

    order_total: sum of line totals of the order (double, 2 decimals).
    running_total: sum of order_total over this and all earlier orders of the same customer,
    rounded to 2 decimals.
    Columns: customer_id, order_id, order_ts, order_total, running_total.
    Order by customer_id, order_ts.
    """
    per_order = (
        t["orders"].where(F.col("status") == "completed")
        .join(t["order_items"], "order_id")
        .groupBy("customer_id", "order_id", "order_ts")
        .agg(F.round(F.sum(_line_total()).cast("double"), 2).alias("order_total"))
    )
    w = Window.partitionBy("customer_id").orderBy("order_ts").rowsBetween(Window.unboundedPreceding, 0)
    return (
        per_order.withColumn("running_total", F.round(F.sum("order_total").over(w), 2))
        .orderBy("customer_id", "order_ts")
    )


def status_by_month(t: Tables) -> DataFrame:
    """Pivot: number of orders per month and status.

    month: first day of the month of order_ts, as a date. Then one column per status, in this
    order: completed, cancelled, returned, holding the count (0 when there are none).
    Order by month. Hint: groupBy(...).pivot("status", [...]).count(), then fill the gaps.
    """
    statuses = ["completed", "cancelled", "returned"]
    return (
        t["orders"]
        .groupBy(F.trunc(F.col("order_ts").cast("date"), "month").alias("month"))
        .pivot("status", statuses)
        .count()
        .fillna(0, subset=statuses)
        .select("month", *statuses)
        .orderBy("month")
    )


def payment_mismatches(t: Tables) -> DataFrame:
    """Reconcile every order (any status) against payments.

    order_total: sum of line totals (double, 2 decimals; 0.0 when the order has no items).
    paid: sum of payments.amount for the order (0.0 when there are none), double, 2 decimals.
    diff = paid - order_total, rounded to 2 decimals.
    Keep only orders where the absolute diff is more than 0.01.
    Columns: order_id, status, order_total, paid, diff. Order by order_id.
    """
    totals = t["order_items"].groupBy("order_id").agg(F.sum(_line_total()).cast("double").alias("order_total"))
    paid = t["payments"].groupBy("order_id").agg(F.sum("amount").cast("double").alias("paid"))
    out = (
        t["orders"].select("order_id", "status")
        .join(totals, "order_id", "left")
        .join(paid, "order_id", "left")
        .select(
            "order_id",
            "status",
            F.round(F.coalesce("order_total", F.lit(0.0)), 2).alias("order_total"),
            F.round(F.coalesce("paid", F.lit(0.0)), 2).alias("paid"),
        )
        .withColumn("diff", F.round(F.col("paid") - F.col("order_total"), 2))
    )
    return out.where(F.abs("diff") > 0.01).orderBy("order_id")
