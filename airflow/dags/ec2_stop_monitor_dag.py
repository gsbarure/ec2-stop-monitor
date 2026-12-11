"""
EC2 Stop Monitor DAG
Orchestrates the EC2 stop monitoring pipeline hourly.
"""
from datetime import datetime, timedelta
import json
import os
import boto3
from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty import EmptyOperator

default_args = {
    "owner": "ec2-monitor",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

BUCKET = os.environ.get("MONITORING_BUCKET", "ec2-stop-monitor-test-652245752236")
AWS_REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")


def check_s3_for_new_records(**context):
    s3 = boto3.client("s3", region_name=AWS_REGION)
    now = datetime.utcnow()
    prefix = f"events/{now.year}/{now.month:02d}/{now.day:02d}/"
    response = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
    objects = response.get("Contents", [])
    cutoff = datetime.utcnow() - timedelta(hours=1)
    new_keys = [
        obj["Key"] for obj in objects
        if obj["LastModified"].replace(tzinfo=None) >= cutoff
    ]
    print(f"Found {len(new_keys)} new record(s)")
    context["ti"].xcom_push(key="new_record_keys", value=new_keys)
    context["ti"].xcom_push(key="record_count", value=len(new_keys))
    return len(new_keys)


def decide_processing_path(**context):
    count = context["ti"].xcom_pull(key="record_count", task_ids="check_s3_records")
    return "validate_records" if count and count > 0 else "no_new_records"


def validate_records(**context):
    s3 = boto3.client("s3", region_name=AWS_REGION)
    keys = context["ti"].xcom_pull(key="new_record_keys", task_ids="check_s3_records")
    required_fields = {"event_name", "event_time", "region", "username", "instance_ids"}
    invalid = []
    for key in keys:
        obj = s3.get_object(Bucket=BUCKET, Key=key)
        record = json.loads(obj["Body"].read())
        missing = required_fields - set(record.keys())
        if missing:
            invalid.append({"key": key, "missing_fields": list(missing)})
    if invalid:
        raise ValueError(f"Invalid records: {json.dumps(invalid, indent=2)}")
    print(f"All {len(keys)} record(s) passed validation.")


def trigger_databricks_job(**context):
    import requests
    keys = context["ti"].xcom_pull(key="new_record_keys", task_ids="check_s3_records")
    host  = os.environ["DATABRICKS_HOST"].rstrip("/")
    token = os.environ["DATABRICKS_TOKEN"]
    job_id = os.environ["DATABRICKS_JOB_ID"]
    today = datetime.utcnow().strftime("%Y/%m/%d")
    response = requests.post(
        f"{host}/api/2.1/jobs/run-now",
        headers={"Authorization": f"Bearer {token}"},
        json={"job_id": int(job_id), "notebook_params": {"processing_date": today}},
        timeout=30
    )
    response.raise_for_status()
    run_id = response.json()["run_id"]
    print(f"Databricks run started: run_id={run_id}")
    context["ti"].xcom_push(key="databricks_run_id", value=run_id)
    return run_id


def verify_processing(**context):
    import requests, time
    host  = os.environ["DATABRICKS_HOST"].rstrip("/")
    token = os.environ["DATABRICKS_TOKEN"]
    run_id = context["ti"].xcom_pull(key="databricks_run_id", task_ids="trigger_databricks")
    terminal_states = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}
    elapsed = 0
    while elapsed < 1800:
        r = requests.get(
            f"{host}/api/2.1/jobs/runs/get",
            headers={"Authorization": f"Bearer {token}"},
            params={"run_id": run_id}, timeout=30
        )
        r.raise_for_status()
        data = r.json()
        state = data["state"]["life_cycle_state"]
        result = data["state"].get("result_state", "")
        print(f"run_id={run_id} state={state} result={result}")
        if state in terminal_states:
            if result == "SUCCESS":
                return "SUCCESS"
            raise Exception(f"Databricks run {run_id} failed: {result}")
        time.sleep(30)
        elapsed += 30
    raise TimeoutError(f"Run {run_id} timed out")


with DAG(
    dag_id="ec2_stop_monitor",
    description="EC2 stop monitoring pipeline orchestration",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule_interval="@hourly",
    catchup=False,
    tags=["ec2", "monitoring", "s3"],
) as dag:

    check_s3_records = PythonOperator(task_id="check_s3_records", python_callable=check_s3_for_new_records)
    branch = BranchPythonOperator(task_id="branch_on_new_records", python_callable=decide_processing_path)
    no_new_records = EmptyOperator(task_id="no_new_records")
    validate = PythonOperator(task_id="validate_records", python_callable=validate_records)
    trigger_databricks = PythonOperator(task_id="trigger_databricks", python_callable=trigger_databricks_job)
    verify = PythonOperator(task_id="verify_processing", python_callable=verify_processing)

    check_s3_records >> branch >> [validate, no_new_records]
    validate >> trigger_databricks >> verify
