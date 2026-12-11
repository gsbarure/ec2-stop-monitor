# Terraform configuration
terraform {
  required_version = ">= 1.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Local backend for state - later can migrate to S3
  backend "local" {
    path = "terraform.tfstate"
  }
}

# AWS Provider
provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "EC2StopMonitoring"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}
