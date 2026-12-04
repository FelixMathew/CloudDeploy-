output "dashboard_name" {
  description = "Name of the CloudWatch observability dashboard"
  value       = aws_cloudwatch_dashboard.main.dashboard_name
}

output "sns_topic_arn" {
  description = "ARN of the optional SNS alarm notification topic"
  value       = try(aws_sns_topic.alarms[0].arn, null)
}

output "alarm_names" {
  description = "List of CloudWatch alarm names provisioned by the monitoring module"
  value = [
    aws_cloudwatch_metric_alarm.ecs_high_cpu.alarm_name,
    aws_cloudwatch_metric_alarm.ecs_high_memory.alarm_name,
    aws_cloudwatch_metric_alarm.alb_high_latency.alarm_name,
    aws_cloudwatch_metric_alarm.alb_target_5xx.alarm_name,
    aws_cloudwatch_metric_alarm.alb_elb_5xx.alarm_name,
    aws_cloudwatch_metric_alarm.alb_unhealthy_hosts.alarm_name,
    aws_cloudwatch_metric_alarm.rds_high_cpu.alarm_name,
  ]
}
