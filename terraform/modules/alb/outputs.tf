output "alb_id" {
  description = "ALB resource ID"
  value       = aws_lb.this.id
}

output "alb_arn" {
  description = "ALB ARN"
  value       = aws_lb.this.arn
}

output "alb_arn_suffix" {
  description = "ALB ARN suffix used in CloudWatch metric dimensions"
  value       = aws_lb.this.arn_suffix
}

output "alb_dns_name" {
  description = "Public DNS hostname of the ALB"
  value       = aws_lb.this.dns_name
}

output "alb_zone_id" {
  description = "Route 53 hosted zone ID for the ALB"
  value       = aws_lb.this.zone_id
}

output "target_group_arn" {
  description = "ARN of the ECS Fargate target group"
  value       = aws_lb_target_group.app.arn
}

output "target_group_arn_suffix" {
  description = "Target group ARN suffix used in CloudWatch metric dimensions"
  value       = aws_lb_target_group.app.arn_suffix
}

output "https_enabled" {
  description = "Whether HTTPS listener (port 443) and HTTP->HTTPS redirect are active"
  value       = local.https_enabled
}

output "listener_arns" {
  description = "List of active ALB listener ARNs for dependency ordering"
  value = compact([
    aws_lb_listener.http.arn,
    try(aws_lb_listener.https[0].arn, null),
  ])
}
