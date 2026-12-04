variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "aws_region" {
  description = "AWS region where the CloudWatch dashboard and alarms reside"
  type        = string
}

variable "ecs_cluster_name" {
  description = "ECS cluster name"
  type        = string
}

variable "ecs_service_name" {
  description = "ECS service name"
  type        = string
}

variable "log_group_name" {
  description = "ECS CloudWatch Log Group name"
  type        = string
}

variable "alb_arn_suffix" {
  description = "ALB ARN suffix for CloudWatch metrics"
  type        = string
}

variable "target_group_arn_suffix" {
  description = "ALB target group ARN suffix for CloudWatch metrics"
  type        = string
}

variable "rds_instance_id" {
  description = "RDS DB instance identifier"
  type        = string
}

variable "alarm_email" {
  description = "Optional email address subscribed to the SNS alarm topic"
  type        = string
  default     = null
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for SNS topic encryption"
  type        = string
  default     = null
}

variable "cpu_alarm_threshold" {
  description = "ECS average CPU utilization percentage threshold"
  type        = number
  default     = 80
}

variable "memory_alarm_threshold" {
  description = "ECS average memory utilization percentage threshold"
  type        = number
  default     = 80
}

variable "alb_latency_threshold_seconds" {
  description = "ALB p95 target response time threshold in seconds"
  type        = number
  default     = 1.0
}

variable "alb_5xx_threshold" {
  description = "1-minute HTTP 5xx count threshold"
  type        = number
  default     = 5
}

variable "rds_cpu_threshold" {
  description = "RDS average CPU utilization percentage threshold"
  type        = number
  default     = 80
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
