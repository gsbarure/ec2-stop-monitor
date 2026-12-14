#!/usr/bin/env python3
"""
Uploads notebooks to Databricks workspace and creates the job.

Usage:
    $env:DATABRICKS_HOST  = "https://dbc-f60505e8-ced2.cloud.databricks.com"
    $env:DATABRICKS_TOKEN = "dapi..."
    python upload_to_databricks.py
"""

import base64
import json
import os
import sys
import requests
from pathlib import Path

DATABRICKS_HOST  = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
DATABRICKS_TOKEN = os.environ.get("DATABRICKS_TOKEN", "")

if not DATABRICKS_HOST or not DATABRICKS_TOKEN:
    print("ERROR: Set DATABRICKS_HOST and DATABRICKS_TOKEN environment variables.", file=sys.stderr)
    sys.exit(1)

HEADERS = {"Authorization": f"Bearer {DATABRICKS_TOKEN}", "Content-Type": "application/json"}
PROJECT_ROOT  = Path(__file__).parent.parent
NOTEBOOKS_DIR = PROJECT_ROOT / "databricks" / "notebooks"


def create_folder(path):
    """Create workspace folder, ignore if already exists."""
    response = requests.post(
        f"{DATABRICKS_HOST}/api/2.0/workspace/mkdirs",
        headers=HEADERS,
        json={"path": path},
        timeout=30
    )
    if response.status_code not in (200, 404):
        response.raise_for_status()
    print(f"Folder ready: {path}")


def upload_notebook(local_path, remote_path):
    with open(local_path, "rb") as f:
        content_b64 = base64.b64encode(f.read()).decode("utf-8")
    payload = {"path": remote_path, "content": content_b64, "language": "PYTHON", "overwrite": True, "format": "SOURCE"}
    response = requests.post(f"{DATABRICKS_HOST}/api/2.0/workspace/import", headers=HEADERS, json=payload, timeout=30)
    response.raise_for_status()
    print(f"Uploaded {local_path.name} -> {remote_path}")


def create_job():
    with open(PROJECT_ROOT / "databricks" / "jobs" / "ec2_monitor_job.json") as f:
        job_spec = json.load(f)
    response = requests.post(f"{DATABRICKS_HOST}/api/2.1/jobs/create", headers=HEADERS, json=job_spec, timeout=30)
    response.raise_for_status()
    job_id = response.json()["job_id"]
    print(f"Created job id={job_id}")
    return job_id


def main():
    print("Uploading notebooks...")
    create_folder("/ec2-stop-monitor")
    for name, remote in [("bronze_ingest.py", "/ec2-stop-monitor/bronze_ingest"), ("silver_transform.py", "/ec2-stop-monitor/silver_transform"), ("gold_aggregate.py", "/ec2-stop-monitor/gold_aggregate")]:
        upload_notebook(NOTEBOOKS_DIR / name, remote)
    job_id = create_job()
    print(f"\nDone! Job ID: {job_id}")
    print(f"Add DATABRICKS_JOB_ID={job_id} to airflow/.env")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
