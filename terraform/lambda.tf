data "archive_file" "lambda" {
  type        = "zip"
  source_file = "${path.module}/../lambda/lambda_function.py"
  output_path = "${path.module}/../lambda/lambda_function.zip"
}

resource "aws_lambda_function" "ec2_stop_monitor" {
  function_name    = "${var.project_name}-${var.environment}"
  filename         = data.archive_file.lambda.output_path
  source_code_hash = data.archive_file.lambda.output_base64sha256
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.12"
  role             = aws_iam_role.lambda_exec.arn
  timeout          = 30
  memory_size      = 128

  environment {
    variables = {
      MONITORING_BUCKET = aws_s3_bucket.monitoring.bucket
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda]
}
