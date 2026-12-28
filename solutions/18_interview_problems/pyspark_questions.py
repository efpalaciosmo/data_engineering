"""Reference solutions: module 18 in PySpark.

``t`` maps table names to DataFrames: t["employees"], t["logins"], ... Return a DataFrame, do not call show().
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


def spark_second_highest_salary(t: dict[str, DataFrame]) -> DataFrame:
    """The second highest DISTINCT salary in the company, as one row (NULL if there is none).

    Columns: salary. (Same question as e01_second_highest_salary.sql.)"""
    e = t["employees"]
    top = e.agg(F.max("salary").alias("top"))
    return e.crossJoin(top).where("salary < top").agg(F.max("salary").alias("salary"))


def spark_departments_without_employees(t: dict[str, DataFrame]) -> DataFrame:
    """Departments that have no employees.

    Columns: dept_id, dept_name. Order by dept_id. (Same question as
    e02_departments_without_employees.sql.)"""
    return t["departments"].join(t["employees"], "dept_id", "left_anti").orderBy("dept_id")


def spark_earn_more_than_manager(t: dict[str, DataFrame]) -> DataFrame:
    """Employees who earn more than their manager.

    Columns: emp_name, salary, manager_salary. Order by emp_name. (Same question as
    e03_earn_more_than_manager.sql.)"""
    e = t["employees"]
    m = e.select(F.col("emp_id").alias("manager_id"), F.col("salary").alias("manager_salary"))
    return (e.join(m, "manager_id").where("salary > manager_salary")
            .select("emp_name", "salary", "manager_salary").orderBy("emp_name"))


def spark_duplicate_transactions(t: dict[str, DataFrame]) -> DataFrame:
    """Transaction ids that appear more than once, with the number of copies.

    Columns: txn_id, copies. Order by txn_id. (Same question as e04_duplicate_transactions.sql.)"""
    return (t["transactions"].groupBy("txn_id").agg(F.count("*").alias("copies"))
            .where("copies > 1").orderBy("txn_id"))


def spark_top3_salaries_per_department(t: dict[str, DataFrame]) -> DataFrame:
    """For each department, the employees whose salary is among its top 3 DISTINCT salaries (ties
    included).

    Columns: dept_name, emp_name, salary. Order by dept_name, salary DESC, emp_name. (Same question as
    m01_top3_salaries_per_department.sql.)"""
    w = Window.partitionBy("dept_id").orderBy(F.desc("salary"))
    return (t["employees"].withColumn("r", F.dense_rank().over(w)).where("r <= 3")
            .join(t["departments"], "dept_id").select("dept_name", "emp_name", "salary")
            .orderBy("dept_name", F.desc("salary"), "emp_name"))


def spark_cancellation_rate(t: dict[str, DataFrame]) -> DataFrame:
    """Per day, the share of trips that were cancelled (by anyone), counting only trips where BOTH the
    client and the driver are not banned. Round to 2 decimals.

    Columns: request_date, cancellation_rate. Order by request_date. (Same question as
    m02_cancellation_rate.sql.)"""
    ok = t["users"].where(~F.col("banned")).select("user_id")
    clients, drivers = ok.withColumnRenamed("user_id", "client_id"), ok.withColumnRenamed("user_id", "driver_id")
    cancelled = F.when(F.col("status").startswith("cancelled"), 1.0).otherwise(0.0)
    return (t["trips"].join(clients, "client_id", "left_semi").join(drivers, "driver_id", "left_semi")
            .groupBy("request_date").agg(F.round(F.avg(cancelled), 2).alias("cancellation_rate"))
            .orderBy("request_date"))


def spark_running_balance(t: dict[str, DataFrame]) -> DataFrame:
    """The balance of each account after every movement. Remove the duplicated movement first.

    Columns: account_id, txn_id, amount, balance. Order by account_id, txn_id. (Same question as
    m03_running_balance.sql.)"""
    w = Window.partitionBy("account_id").orderBy("txn_ts", "txn_id")
    return (t["transactions"].dropDuplicates(["txn_id"]).withColumn("balance", F.sum("amount").over(w))
            .select("account_id", "txn_id", "amount", "balance").orderBy("account_id", "txn_id"))


def spark_monthly_active_users(t: dict[str, DataFrame]) -> DataFrame:
    """Monthly active users (distinct) and the change from the previous month (NULL for the first). month
    is the first day of the month.

    Columns: month, active_users, change. Order by month. (Same question as
    m04_monthly_active_users.sql.)"""
    m = (t["logins"].groupBy(F.trunc("login_date", "month").alias("month"))
         .agg(F.countDistinct("user_id").alias("active_users")))
    return (m.withColumn("change", F.col("active_users") - F.lag("active_users").over(Window.orderBy("month")))
            .orderBy("month"))


def spark_median_salary(t: dict[str, DataFrame]) -> DataFrame:
    """The median salary of each department, without using a median or percentile function.

    Columns: dept_id, median_salary. Order by dept_id. (Same question as m05_median_salary.sql.)"""
    by_dept = Window.partitionBy("dept_id")
    r = (t["employees"].withColumn("rn", F.row_number().over(by_dept.orderBy("salary", "emp_id")))
         .withColumn("n", F.count("*").over(by_dept)))
    middle = (F.col("rn") == F.floor((F.col("n") + 1) / 2)) | (F.col("rn") == F.floor((F.col("n") + 2) / 2))
    return r.where(middle).groupBy("dept_id").agg(F.avg("salary").alias("median_salary")).orderBy("dept_id")


def spark_login_streaks(t: dict[str, DataFrame]) -> DataFrame:
    """Users who logged in on 3 or more consecutive days: one row per streak, with its first day, last day
    and length. A day with several logins counts once.

    Columns: user_id, first_day, last_day, days. Order by user_id, first_day. (Same question as
    h01_login_streaks.sql.)"""
    w = Window.partitionBy("user_id").orderBy("login_date")
    days = t["logins"].distinct()
    return (days.withColumn("island", F.date_sub("login_date", F.row_number().over(w)))
            .groupBy("user_id", "island")
            .agg(F.min("login_date").alias("first_day"), F.max("login_date").alias("last_day"),
                 F.count("*").alias("days"))
            .where("days >= 3").drop("island").orderBy("user_id", "first_day"))


def spark_next_day_retention(t: dict[str, DataFrame]) -> DataFrame:
    """For each first-login date (the cohort): how many users started that day, and the share of them (2
    decimals) who logged in again the next day.

    Columns: cohort_date, users, retention. Order by cohort_date. (Same question as
    h02_next_day_retention.sql.)"""
    firsts = t["logins"].groupBy("user_id").agg(F.min("login_date").alias("cohort_date"))
    next_day = (t["logins"].distinct()
                .select("user_id", F.date_sub("login_date", 1).alias("cohort_date"), F.lit(1).alias("back")))
    return (firsts.join(next_day, ["user_id", "cohort_date"], "left")
            .groupBy("cohort_date")
            .agg(F.count("*").alias("users"), F.round(F.count("back") / F.count("*"), 2).alias("retention"))
            .orderBy("cohort_date"))


def spark_mutual_friends(t: dict[str, DataFrame]) -> DataFrame:
    """For every pair of users who are friends, how many friends they have in common (include pairs with
    0).

    Columns: user_a, user_b, mutual. Order by user_a, user_b. (Same question as h03_mutual_friends.sql.)"""
    fr = t["friendships"]
    edges = fr.select(F.col("user_a").alias("u"), F.col("user_b").alias("f")).unionByName(
        fr.select(F.col("user_b").alias("u"), F.col("user_a").alias("f")))
    of_a = edges.withColumnRenamed("u", "user_a")
    of_b = edges.withColumnRenamed("u", "user_b").withColumn("common", F.lit(1))
    return (fr.join(of_a, "user_a").join(of_b, ["user_b", "f"], "left")
            .groupBy("user_a", "user_b").agg(F.count("common").alias("mutual"))
            .orderBy("user_a", "user_b"))


def spark_sessions(t: dict[str, DataFrame]) -> DataFrame:
    """Group each account's movements (without the duplicate) into sessions: a new session starts when more
    than 30 minutes passed since the previous movement. Sessions are numbered 1, 2, 3...

    Columns: account_id, session, movements, net_amount. Order by account_id, session. (Same question as
    h04_sessions.sql.)"""
    w = Window.partitionBy("account_id").orderBy("txn_ts")
    gap = F.unix_timestamp("txn_ts") - F.unix_timestamp(F.lag("txn_ts").over(w))
    return (t["transactions"].dropDuplicates(["txn_id"])
            .withColumn("is_new", F.when(gap <= 30 * 60, 0).otherwise(1))
            .withColumn("session", F.sum("is_new").over(w))
            .groupBy("account_id", "session")
            .agg(F.count("*").alias("movements"), F.sum("amount").alias("net_amount"))
            .orderBy("account_id", "session"))
