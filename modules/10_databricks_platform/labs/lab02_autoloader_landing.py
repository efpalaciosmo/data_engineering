# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 · Auto Loader into bronze
# MAGIC We simulate an upstream system dropping JSON files into a volume, then ingest them
# MAGIC incrementally. Rerun the generator cell, then the ingest cell, and watch only new files load.

# COMMAND ----------

import json
import random
import uuid
from datetime import datetime, timedelta, timezone

CATALOG = "workspace"
LANDING = f"/Volumes/{CATALOG}/bronze/landing/orders"
CHECKPOINTS = f"/Volumes/{CATALOG}/bronze/landing/_checkpoints/orders"
dbutils.fs.mkdirs(LANDING)

def drop_file(n=200, bad_ratio=0.02):
    now = datetime.now(timezone.utc)
    rows = []
    for _ in range(n):
        row = {
            "order_id": str(uuid.uuid4()),
            "customer_id": random.randint(1, 500),
            "amount": round(random.uniform(5, 500), 2),
            "currency": random.choice(["COP", "USD"]),
            "created_at": (now - timedelta(minutes=random.randint(0, 600))).isoformat(),
        }
        if random.random() < bad_ratio:
            row["amount"] = "not-a-number"  # lands in _rescued_data
        rows.append(json.dumps(row))
    path = f"{LANDING}/orders_{now:%Y%m%dT%H%M%S}_{uuid.uuid4().hex[:6]}.json"
    dbutils.fs.put(path, "\n".join(rows))
    return path

print(drop_file())

# COMMAND ----------

(spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", f"{CHECKPOINTS}/schema")
    .option("cloudFiles.inferColumnTypes", "true")
    .option("cloudFiles.schemaHints", "amount DOUBLE, created_at TIMESTAMP")
    .load(LANDING)
    .selectExpr("*", "_metadata.file_path AS _source_file", "current_timestamp() AS _ingested_at")
    .writeStream
    .option("checkpointLocation", f"{CHECKPOINTS}/data")
    .trigger(availableNow=True)
    .toTable(f"{CATALOG}.bronze.orders_raw")
    .awaitTermination())

display(spark.sql(f"SELECT count(*) AS n, count(_rescued_data) AS rescued FROM {CATALOG}.bronze.orders_raw"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## TODO
# MAGIC 1. Run the generator twice more and the ingest cell once. Confirm the count grew by exactly 400.
# MAGIC 2. Query the rows where `_rescued_data IS NOT NULL`. What would you do with them in silver?
# MAGIC 3. Rewrite the ingest with `COPY INTO` (SQL). When would you prefer it over Auto Loader?
# MAGIC 4. Explain directory listing vs file notification mode, and when each is appropriate on Azure.
