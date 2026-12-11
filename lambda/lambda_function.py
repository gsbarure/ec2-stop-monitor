import json
import os
import boto3
from datetime import datetime

s3 = boto3.client("s3")
BUCKET_NAME = os.environ["MONITORING_BUCKET"]


def lambda_handler(event, context):
    print("===== EC2 STOP MONITORING STARTED =====")

    detail = event.get("detail", {})
    event_name = detail.get("eventName")
    event_source = event.get("source")
    event_time = event.get("time")
    region = event.get("region")

    instances = (
        detail.get("requestParameters", {})
        .get("instancesSet", {})
        .get("items", [])
    )
    instance_ids = [item.get("instanceId") for item in instances]

    user_identity = detail.get("userIdentity", {})
    username = user_identity.get("userName", "Unknown")

    print("Event Name:", event_name)
    print("Event Source:", event_source)
    print("Event Time:", event_time)
    print("Region:", region)
    print("Username:", username)
    print("Instance IDs:", instance_ids)

    record = {
        "event_name": event_name,
        "event_source": event_source,
        "event_time": event_time,
        "region": region,
        "username": username,
        "instance_ids": instance_ids,
        "processed_at": datetime.utcnow().isoformat() + "Z"
    }

    now = datetime.utcnow()
    instance_suffix = instance_ids[0] if instance_ids else "unknown"
    s3_key = (
        f"events/{now.year}/{now.month:02d}/{now.day:02d}/"
        f"{now.strftime('%H%M%S')}_{instance_suffix}.json"
    )

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=s3_key,
        Body=json.dumps(record, indent=2),
        ContentType="application/json"
    )

    print(f"Record written to s3://{BUCKET_NAME}/{s3_key}")

    return {
        "status": "SUCCESS",
        "event_name": event_name,
        "username": username,
        "instance_ids": instance_ids,
        "s3_key": s3_key
    }
