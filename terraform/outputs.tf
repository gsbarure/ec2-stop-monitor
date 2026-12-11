output "lambda_role_arn" {
  description = "IAM role ARN for the Lambda execution role"
  value       = aws_iam_role.lambda_exec.arn
}

output "monitoring_bucket_name" {
  description = "S3 bucket name for monitoring records"
  value       = aws_s3_bucket.monitoring.bucket
}

output "monitoring_bucket_arn" {
  description = "S3 bucket ARN for monitoring records"
  value       = aws_s3_bucket.monitoring.arn
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group name for Lambda logs"
  value       = aws_cloudwatch_log_group.lambda.name
}

output "lambda_function_name" {
  description = "Lambda function name"
  value       = aws_lambda_function.ec2_stop_monitor.function_name
}

output "lambda_function_arn" {
  description = "Lambda function ARN"
  value       = aws_lambda_function.ec2_stop_monitor.arn
}

output "eventbridge_rule_name" {
  description = "EventBridge rule name"
  value       = aws_cloudwatch_event_rule.ec2_stop.name
}

output "athena_workgroup" {
  description = "Athena workgroup name"
  value       = aws_athena_workgroup.ec2_monitor.name
}

output "glue_database_name" {
  description = "Glue database name for Athena queries"
  value       = aws_glue_catalog_database.ec2_monitor.name
}

output "glue_table_name" {
  description = "Glue table name for ec2_stop_events"
  value       = aws_glue_catalog_table.ec2_stop_events.name
}
