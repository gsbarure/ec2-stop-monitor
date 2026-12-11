resource "aws_cloudwatch_event_rule" "ec2_stop" {
  name        = "${var.project_name}-ec2-stop-rule-${var.environment}"
  description = "Triggers Lambda when an EC2 instance is stopped"

  event_pattern = jsonencode({
    source      = ["aws.ec2"]
    detail-type = ["AWS API Call via CloudTrail"]
    detail = {
      eventName = ["StopInstances"]
    }
  })
}

resource "aws_cloudwatch_event_target" "lambda" {
  rule      = aws_cloudwatch_event_rule.ec2_stop.name
  target_id = "EC2StopMonitorLambda"
  arn       = aws_lambda_function.ec2_stop_monitor.arn
}

resource "aws_lambda_permission" "eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.ec2_stop_monitor.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.ec2_stop.arn
}
