# EC2 Stop Monitoring Platform

An end-to-end AWS monitoring platform that detects when EC2 instances are stopped, records the event, and processes the data through a modern data pipeline.

## Architecture

```
EC2 → CloudTrail → EventBridge → Lambda → S3 → Athena
```

Additional components added in later phases:
- **Terraform** – Infrastructure as Code
- **GitHub Actions** – CI/CD pipeline
- **Apache Airflow** – DAG orchestration
- **Databricks** – PySpark + Delta Lake data processing

## How it works

1. An EC2 instance is stopped.
2. CloudTrail records the `StopInstances` API event.
3. EventBridge detects the event and triggers Lambda.
4. Lambda extracts instance ID, username, timestamp, region, and event name.
5. Lambda stores the monitoring record as JSON in S3.
6. CloudWatch stores Lambda execution logs.
7. Athena queries the S3 records for analysis.

## Project structure

```
├── terraform/          # All infrastructure as code
│   ├── main.tf         # Provider and backend configuration
│   ├── variables.tf    # Input variables
│   ├── outputs.tf      # Stack outputs
│   └── terraform.tfvars  # Variable values (gitignored)
├── lambda/             # Lambda function code (added Phase 2)
├── airflow/            # Airflow DAGs (added Phase 4)
├── databricks/         # Databricks jobs and notebooks (added Phase 5)
├── .github/workflows/  # GitHub Actions CI/CD (added Phase 3)
└── README.md
```

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Terraform | >= 1.0 | `winget install HashiCorp.Terraform` |
| AWS CLI | >= 2.0 | `winget install Amazon.AWSCLI` |
| Git | >= 2.0 | `winget install Git.Git` |
| Python | >= 3.11 | `winget install Python.Python.3.11` |
| Docker | latest | For local Airflow |

## AWS authentication

Configure your credentials locally before running any Terraform commands:

```powershell
aws configure
# Enter: AWS Access Key ID, Secret Access Key, region (us-east-1), output format (json)
```

Verify the configuration:

```powershell
aws sts get-caller-identity
```

For CI/CD, store credentials as GitHub repository secrets:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_DEFAULT_REGION`

Never commit credentials to source control.

## Getting started

```powershell
# Clone the repository
git clone https://github.com/gsbarure/ec2-stop-monitor.git
cd ec2-stop-monitor

# Initialize Terraform
cd terraform
terraform init
terraform validate
terraform plan
```

## Implementation phases

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Terraform foundation – provider, variables, backend | ✅ Complete |
| 2 | IAM role, S3 bucket, CloudWatch log group | ⏳ Pending |
| 3 | Lambda function + EventBridge rule | ⏳ Pending |
| 4 | GitHub Actions CI/CD pipeline | ⏳ Pending |
| 5 | Airflow DAGs (local Docker) | ⏳ Pending |
| 6 | Databricks – Bronze/Silver/Gold Delta Lake | ⏳ Pending |
| 7 | Athena queries and reporting | ⏳ Pending |

## AWS region

`us-east-1`

## Cost notes

- Lambda: free tier covers 1M requests/month.
- S3: minimal cost for JSON event storage.
- CloudWatch: free tier covers basic logging.
- Athena: charged per query scan (~$5/TB).
- No NAT Gateways used.
- Databricks uses short-running clusters only.
