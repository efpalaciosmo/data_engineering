"""The same interview questions, now with the DataFrame API.

``t`` maps table names to DataFrames: t["employees"], t["logins"], ... Return a DataFrame, do not call show().
"""

from __future__ import annotations

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


def spark_second_highest_salary(t: dict[str, DataFrame]) -> DataFrame:
    """The second highest DISTINCT salary in the company, as one row (NULL if there is none).

    Columns: salary. (Same question as e01_second_highest_salary.sql.)"""
    raise NotImplementedError


def spark_departments_without_employees(t: dict[str, DataFrame]) -> DataFrame:
    """Departments that have no employees.

    Columns: dept_id, dept_name. Order by dept_id. (Same question as
    e02_departments_without_employees.sql.)"""
    raise NotImplementedError


def spark_earn_more_than_manager(t: dict[str, DataFrame]) -> DataFrame:
    """Employees who earn more than their manager.

    Columns: emp_name, salary, manager_salary. Order by emp_name. (Same question as
    e03_earn_more_than_manager.sql.)"""
    raise NotImplementedError


def spark_duplicate_transactions(t: dict[str, DataFrame]) -> DataFrame:
    """Transaction ids that appear more than once, with the number of copies.

    Columns: txn_id, copies. Order by txn_id. (Same question as e04_duplicate_transactions.sql.)"""
    raise NotImplementedError


def spark_top3_salaries_per_department(t: dict[str, DataFrame]) -> DataFrame:
    """For each department, the employees whose salary is among its top 3 DISTINCT salaries (ties
    included).

    Columns: dept_name, emp_name, salary. Order by dept_name, salary DESC, emp_name. (Same question as
    m01_top3_salaries_per_department.sql.)"""
    raise NotImplementedError


def spark_cancellation_rate(t: dict[str, DataFrame]) -> DataFrame:
    """Per day, the share of trips that were cancelled (by anyone), counting only trips where BOTH the
    client and the driver are not banned. Round to 2 decimals.

    Columns: request_date, cancellation_rate. Order by request_date. (Same question as
    m02_cancellation_rate.sql.)"""
    raise NotImplementedError


def spark_running_balance(t: dict[str, DataFrame]) -> DataFrame:
    """The balance of each account after every movement. Remove the duplicated movement first.

    Columns: account_id, txn_id, amount, balance. Order by account_id, txn_id. (Same question as
    m03_running_balance.sql.)"""
    raise NotImplementedError


def spark_monthly_active_users(t: dict[str, DataFrame]) -> DataFrame:
    """Monthly active users (distinct) and the change from the previous month (NULL for the first). month
    is the first day of the month.

    Columns: month, active_users, change. Order by month. (Same question as
    m04_monthly_active_users.sql.)"""
    raise NotImplementedError


def spark_median_salary(t: dict[str, DataFrame]) -> DataFrame:
    """The median salary of each department, without using a median or percentile function.

    Columns: dept_id, median_salary. Order by dept_id. (Same question as m05_median_salary.sql.)"""
    raise NotImplementedError


def spark_login_streaks(t: dict[str, DataFrame]) -> DataFrame:
    """Users who logged in on 3 or more consecutive days: one row per streak, with its first day, last day
    and length. A day with several logins counts once.

    Columns: user_id, first_day, last_day, days. Order by user_id, first_day. (Same question as
    h01_login_streaks.sql.)"""
    raise NotImplementedError


def spark_next_day_retention(t: dict[str, DataFrame]) -> DataFrame:
    """For each first-login date (the cohort): how many users started that day, and the share of them (2
    decimals) who logged in again the next day.

    Columns: cohort_date, users, retention. Order by cohort_date. (Same question as
    h02_next_day_retention.sql.)"""
    raise NotImplementedError


def spark_mutual_friends(t: dict[str, DataFrame]) -> DataFrame:
    """For every pair of users who are friends, how many friends they have in common (include pairs with
    0).

    Columns: user_a, user_b, mutual. Order by user_a, user_b. (Same question as h03_mutual_friends.sql.)"""
    raise NotImplementedError


def spark_sessions(t: dict[str, DataFrame]) -> DataFrame:
    """Group each account's movements (without the duplicate) into sessions: a new session starts when more
    than 30 minutes passed since the previous movement. Sessions are numbered 1, 2, 3...

    Columns: account_id, session, movements, net_amount. Order by account_id, session. (Same question as
    h04_sessions.sql.)"""
    raise NotImplementedError
