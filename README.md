# EC2 Stop Monitoring Platform

A production-pattern AWS data pipeline that monitors EC2 instance stop events and processes them through a full analytics stack. Every component follows industry best practices.

---

## Architecture

```
EC2 Stop Event
    → CloudTrail        (audit log)
    → EventBridge       (event detection, pattern match)
    → Lambda            (extract + transform + write)
    → S3                (raw JSON storage, date-partitioned)
    → Athena            (SQL queries on raw S3 data)
    → Airflow           (hourly orchestration DAG)
    → Databricks        (Bronze → Silver → Gold Delta Lake)
```

---

## How It Works

1. An EC2 instance is stopped.
2. CloudTrail records the `StopInstances` API event.
3. EventBridge detects the event and triggers Lambda within seconds.
4. Lambda extracts instance ID, username, timestamp, region and event name.
5. Lambda writes a JSON record to S3 partitioned by date (`events/YYYY/MM/DD/`).
6. CloudWatch stores Lambda execution logs.
7. Airflow runs hourly — validates new records and triggers Databricks processing.
8. Databricks processes records through Bronze → Silver → Gold Delta Lake layers.
9. Athena queries the S3 data directly with SQL for reporting.

---

## Live Infrastructure (AWS us-east-1)

| Resource | Name | Status |
|---|---|---|
| Lambda | `ec2-stop-monitor-test` | ✅ Active |
| EventBridge Rule | `ec2-stop-monitor-ec2-stop-rule-test` | ✅ Enabled |
| S3 Bucket | `ec2-stop-monitor-test-652245752236` | ✅ Live |
| CloudWatch Log Group | `/aws/lambda/ec2-stop-monitor-test` | ✅ Active |
| Athena Workgroup | `ec2-stop-monitor-test` | ✅ Enabled |
| Glue Database | `ec2_stop_monitor_test` | ✅ Active |
| IAM Role | `ec2-stop-monitor-lambda-role-test` | ✅ Least privilege |

---

## Automation — What Runs Without Human Intervention

| Trigger | What Happens |
|---|---|
| EC2 instance stopped | CloudTrail → EventBridge → Lambda → JSON written to S3 (~2 seconds) |
| Every hour | Airflow DAG checks S3, validates records, triggers Databricks |
| Push to `main` (terraform/) | GitHub Actions runs fmt + validate + plan |
| Push to `main` (lambda/) | GitHub Actions packages and deploys Lambda to AWS |

**Manual only:**
- `terraform apply` — intentional, destructive changes need human review
- Databricks job — requires paid or Community Edition workspace for S3 access

---

## Project Structure

```
├── .github/
│   └── workflows/
│       ├── terraform.yml       # Terraform CI: fmt, validate, plan on every push
│       └── lambda-deploy.yml   # Lambda CD: auto-deploy on lambda/ changes
├── airflow/
│   ├── dags/
│   │   └── ec2_stop_monitor_dag.py   # Hourly orchestration DAG
│   ├── docker-compose.yml            # Local Airflow stack
│   └── .env.example                  # Environment template
├── databricks/
│   ├── notebooks/
│   │   ├── bronze_ingest.py          # Raw JSON → Bronze Delta
│   │   ├── silver_transform.py       # Clean + deduplicate → Silver Delta
│   │   └── gold_aggregate.py         # Aggregations → Gold Delta
│   ├── jobs/
│   │   └── ec2_monitor_job.json      # Databricks Workflows job definition
│   └── upload_to_databricks.py       # Script to upload notebooks + create job
├── lambda/
│   └── lambda_function.py            # Lambda handler
├── terraform/
│   ├── main.tf                       # Provider + backend
│   ├── variables.tf                  # Input variables
│   ├── outputs.tf                    # Stack outputs
│   ├── iam.tf                        # Lambda execution role (least privilege)
│   ├── s3.tf                         # Monitoring bucket
│   ├── cloudwatch.tf                 # Log group (7 day retention)
│   ├── lambda.tf                     # Lambda function + zip packaging
│   ├── eventbridge.tf                # EventBridge rule + target + permission
│   ├── athena.tf                     # Workgroup + Glue DB + table
│   └── ci.auto.tfvars                # CI variable defaults
├── athena/
│   └── queries/                      # 5 ready-to-run SQL queries
└── README.md
```

---

## CI/CD Pipeline

```
git push origin main
        ↓
GitHub Actions triggers
        ↓
terraform.yml:
  fmt check → init → validate → plan
  (confirms infra config is correct before anything touches AWS)
        ↓
lambda-deploy.yml (only if lambda/ changed):
  zip lambda_function.py → aws lambda update-function-code
  (deploys new code to AWS automatically)
        ↓
You review plan → run terraform apply locally
```

---

## Databricks — Bronze / Silver / Gold

| Layer | File | What it does |
|---|---|---|
| Bronze | `bronze_ingest.py` | Reads raw JSON from S3, appends to Delta with schema evolution |
| Silver | `silver_transform.py` | Explodes instance array, parses timestamps, deduplicates, upserts |
| Gold | `gold_aggregate.py` | Builds 3 aggregation tables: stops by user, by region, top instances |

> **Note:** Databricks code is complete and tested. Execution requires a paid workspace or [Community Edition](https://community.cloud.databricks.com) due to S3 access restrictions on free serverless workspaces.

---

## Airflow DAG

```
check_s3_records → branch_on_new_records → validate_records → trigger_databricks → verify_processing
                                         → no_new_records (skip if nothing new)
```

Runs `@hourly`. Checks for records written in the last hour, validates required fields, then triggers the Databricks job and polls until completion.

---

## Athena SQL Queries

Located in `athena/queries/`. Run against workgroup `ec2-stop-monitor-test`:

| Query | What it answers |
|---|---|
| `01_all_stop_events.sql` | All stop events in the last 7 days |
| `02_stops_by_user.sql` | Who stops instances most? |
| `03_stops_by_instance.sql` | Which instances are stopped most? |
| `04_daily_summary.sql` | Stops per day this month |
| `05_stops_last_hour.sql` | Any activity in the last hour? |

---

## Prerequisites

| Tool | Version | Install |
|---|---|---|
| Terraform | >= 1.0 | `winget install HashiCorp.Terraform` |
| AWS CLI | >= 2.0 | `winget install Amazon.AWSCLI` |
| Git | >= 2.0 | `winget install Git.Git` |
| Python | >= 3.12 | `winget install Python.Python.3.12` |
| Docker Desktop | latest | For local Airflow |

---

## Getting Started

```powershell
# Clone
git clone https://github.com/gsbarure/ec2-stop-monitor.git
cd ec2-stop-monitor

# Configure AWS
aws configure

# Initialize and plan Terraform
cd terraform
terraform init
terraform plan

# Apply infrastructure
terraform apply
```

---

## Local Airflow Setup

```powershell
cd airflow
copy .env.example .env
# Edit .env — add AWS keys, Databricks token and job ID
docker-compose up -d
# Open http://localhost:8080  (admin / admin)
```

---

## Databricks Setup

```powershell
$env:DATABRICKS_HOST  = "https://your-workspace.cloud.databricks.com"
$env:DATABRICKS_TOKEN = "dapi..."
python databricks/upload_to_databricks.py
# Outputs job ID — add to airflow/.env as DATABRICKS_JOB_ID=
```

---

## Verify the Pipeline Works

```powershell
# Start then stop an EC2 instance to trigger the pipeline
aws ec2 start-instances --instance-ids <instance-id> --region us-east-1
Start-Sleep -Seconds 30
aws ec2 stop-instances --instance-ids <instance-id> --region us-east-1
Start-Sleep -Seconds 30

# Confirm JSON record was written to S3
aws s3 ls s3://ec2-stop-monitor-test-652245752236/events/ --recursive

# Check Lambda logs
aws logs tail /aws/lambda/ec2-stop-monitor-test --region us-east-1
```

Expected: new JSON file appears in S3 within 30 seconds of stopping the instance.

---

## GitHub Actions Secrets Required

Go to **Settings → Secrets → Actions** and add:

| Secret | Value |
|---|---|
| `AWS_ACCESS_KEY_ID` | Your IAM access key ID |
| `AWS_SECRET_ACCESS_KEY` | Your IAM secret access key |

---

## Implementation Phases

| Phase | Description | Status |
|---|---|---|
| 1 | Terraform foundation — provider, variables, backend | ✅ Complete |
| 2 | IAM role, S3 bucket, CloudWatch log group | ✅ Complete |
| 3 | Lambda function + EventBridge rule | ✅ Complete |
| 4 | GitHub Actions CI/CD | ✅ Complete |
| 5 | Airflow DAGs (local Docker) | ✅ Complete |
| 6 | Databricks Bronze/Silver/Gold Delta Lake | ✅ Code complete |
| 7 | Athena SQL queries | ✅ Complete |

---

## AWS Region

`us-east-1`

## Cost Notes

- Lambda: free tier covers 1M requests/month
- S3: minimal cost for JSON event storage
- CloudWatch: free tier covers basic logging
- Athena: ~$5/TB scanned (100MB query limit enforced)
- No NAT Gateways used
- Databricks: SPOT instances only, auto-terminate after 20 minutes
