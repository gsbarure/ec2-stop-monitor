# Databricks notebook: Silver Layer
# Cleans, flattens, deduplicates Bronze data

from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, explode, to_timestamp, trim, upper, when, lit, current_timestamp
from pyspark.sql.types import StringType

dbutils.widgets.text("delta_bronze_path", "/mnt/ec2-monitor/bronze/ec2_stop_events")
dbutils.widgets.text("delta_silver_path", "/mnt/ec2-monitor/silver/ec2_stop_events")

BRONZE_PATH = dbutils.widgets.get("delta_bronze_path")
SILVER_PATH = dbutils.widgets.get("delta_silver_path")

spark = SparkSession.builder.appName("EC2StopMonitor-Silver").getOrCreate()
bronze_df = spark.read.format("delta").load(BRONZE_PATH)

silver_df = (
    bronze_df
    .withColumn("instance_id", explode(col("instance_ids")))
    .withColumn("event_timestamp", to_timestamp(col("event_time")))
    .withColumn("username", trim(upper(col("username").cast(StringType()))))
    .withColumn("username", when(col("username") == "UNKNOWN", lit("SERVICE_ACCOUNT")).otherwise(col("username")))
    .select("event_name", "event_timestamp", "region", "username", "instance_id", "_ingested_at", "_source_file", current_timestamp().alias("_transformed_at"))
    .filter(col("instance_id").isNotNull())
    .filter(col("event_timestamp").isNotNull())
    .dropDuplicates(["event_timestamp", "instance_id"])
)

record_count = silver_df.count()
if record_count == 0:
    dbutils.notebook.exit("NO_DATA")

if DeltaTable.isDeltaTable(spark, SILVER_PATH):
    delta_table = DeltaTable.forPath(spark, SILVER_PATH)
    (delta_table.alias("target").merge(silver_df.alias("source"), "target.event_timestamp = source.event_timestamp AND target.instance_id = source.instance_id").whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
else:
    silver_df.write.format("delta").mode("overwrite").option("mergeSchema", "true").save(SILVER_PATH)

print(f"Silver complete: {record_count} records -> {SILVER_PATH}")
dbutils.notebook.exit(f"SUCCESS:{record_count}")
