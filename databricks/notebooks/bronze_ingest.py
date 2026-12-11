# Databricks notebook: Bronze Layer
# Reads raw JSON from S3, writes to Delta Lake as-is

from pyspark.sql import SparkSession
from pyspark.sql.functions import current_timestamp, input_file_name

dbutils.widgets.text("s3_source_path", "s3://ec2-stop-monitor-test-652245752236/events/")
dbutils.widgets.text("delta_bronze_path", "/mnt/ec2-monitor/bronze/ec2_stop_events")
dbutils.widgets.text("processing_date", "")

S3_SOURCE    = dbutils.widgets.get("s3_source_path")
BRONZE_PATH  = dbutils.widgets.get("delta_bronze_path")
PROCESS_DATE = dbutils.widgets.get("processing_date")

spark = SparkSession.builder.appName("EC2StopMonitor-Bronze").getOrCreate()

read_path = f"{S3_SOURCE}{PROCESS_DATE}" if PROCESS_DATE else S3_SOURCE
print(f"Reading raw JSON from: {read_path}")

raw_df = (
    spark.read
    .option("multiLine", False)
    .option("mode", "PERMISSIVE")
    .json(read_path)
    .withColumn("_ingested_at", current_timestamp())
    .withColumn("_source_file", input_file_name())
)

record_count = raw_df.count()
print(f"Records read: {record_count}")

if record_count == 0:
    dbutils.notebook.exit("NO_DATA")

(
    raw_df.write
    .format("delta")
    .mode("append")
    .option("mergeSchema", "true")
    .save(BRONZE_PATH)
)

print(f"Bronze write complete: {record_count} records -> {BRONZE_PATH}")
dbutils.notebook.exit(f"SUCCESS:{record_count}")
