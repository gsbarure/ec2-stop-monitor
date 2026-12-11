# Databricks notebook: Gold Layer
# Builds aggregated reporting tables

from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, countDistinct, to_date, current_timestamp, max as spark_max

dbutils.widgets.text("delta_silver_path", "/mnt/ec2-monitor/silver/ec2_stop_events")
dbutils.widgets.text("delta_gold_path",   "/mnt/ec2-monitor/gold")

SILVER_PATH = dbutils.widgets.get("delta_silver_path")
GOLD_PATH   = dbutils.widgets.get("delta_gold_path")

spark = SparkSession.builder.appName("EC2StopMonitor-Gold").getOrCreate()
silver_df = spark.read.format("delta").load(SILVER_PATH).withColumn("event_date", to_date(col("event_timestamp")))

stops_by_user = (silver_df.groupBy("event_date", "username", "region").agg(count("instance_id").alias("stop_count"), countDistinct("instance_id").alias("unique_instances"), spark_max("_transformed_at").alias("last_updated")).withColumn("_gold_updated_at", current_timestamp()))
stops_by_user.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{GOLD_PATH}/stops_by_user_per_day")

stops_by_region = (silver_df.groupBy("event_date", "region").agg(count("instance_id").alias("stop_count"), countDistinct("username").alias("unique_users"), countDistinct("instance_id").alias("unique_instances")).withColumn("_gold_updated_at", current_timestamp()))
stops_by_region.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{GOLD_PATH}/stops_by_region_per_day")

top_instances = (silver_df.groupBy("instance_id", "region").agg(count("*").alias("total_stops"), countDistinct("username").alias("unique_users"), spark_max("event_timestamp").alias("last_stopped_at")).orderBy(col("total_stops").desc()).withColumn("_gold_updated_at", current_timestamp()))
top_instances.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{GOLD_PATH}/top_stopped_instances")

dbutils.notebook.exit("SUCCESS")
