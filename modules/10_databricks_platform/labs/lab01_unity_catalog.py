# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 01 · Unity Catalog basics
# MAGIC Run on serverless. In Free Edition your catalog is `workspace`. On Azure Databricks, use a
# MAGIC catalog you own (for example `dev`).

# COMMAND ----------

CATALOG = "workspace"
spark.sql(f"USE CATALOG {CATALOG}")
for schema in ["bronze", "silver", "gold"]:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {schema} COMMENT 'medallion layer: {schema}'")
spark.sql("CREATE VOLUME IF NOT EXISTS bronze.landing COMMENT 'raw files land here'")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- A managed Delta table from the built-in sample data
# MAGIC CREATE OR REPLACE TABLE silver.trips
# MAGIC CLUSTER BY (pickup_zip)
# MAGIC AS SELECT * FROM samples.nyctaxi.trips;
# MAGIC
# MAGIC DESCRIBE DETAIL silver.trips;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW gold.daily_revenue AS
# MAGIC SELECT date(tpep_pickup_datetime) AS day, count(*) AS trips, round(sum(fare_amount), 2) AS revenue
# MAGIC FROM silver.trips GROUP BY ALL;
# MAGIC
# MAGIC SELECT * FROM gold.daily_revenue ORDER BY day LIMIT 10;

# COMMAND ----------

# MAGIC %md
# MAGIC ## TODO
# MAGIC 1. Write the GRANT statements so a group `analysts` can query `gold.daily_revenue` but not `silver.trips`.
# MAGIC    (Free Edition may not let you create groups; write the SQL anyway, it is exam material.)
# MAGIC 2. Run `DESCRIBE HISTORY silver.trips` and explain each column you see.
# MAGIC 3. Open Catalog Explorer → `gold.daily_revenue` → Lineage. What upstream tables are shown?
# MAGIC 4. What is the difference between `DROP TABLE` on a managed vs an external table?
