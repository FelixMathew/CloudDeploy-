variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "app_name" {
  description = "Application name passed into APP_NAME environment variable"
  type        = string
  default     = "CloudDeploy"
}

variable "environment" {
  description = "Deployment environment name (dev, staging, production)"
  type        = string
}

variable "aws_region" {
  description = "AWS region for CloudWatch Logs configuration"
  type        = string
}

variable "cluster_name" {
  description = "Name of the ECS cluster"
  type        = string
}

variable "service_name" {
  description = "Name of the ECS service"
  type        = string
}

variable "container_name" {
  description = "Container name inside the ECS task definition"
  type        = string
  default     = "clouddeploy-api"
}

variable "container_image" {
  description = "Full container image URI with immutable tag (e.g. ECR_URI:sha-xxxxxxx)"
  type        = string
}

variable "container_port" {
  description = "Container HTTP port"
  type        = number
  default     = 8000
}

variable "task_cpu" {
  description = "Fargate task CPU units (256 = 0.25 vCPU, 512 = 0.5 vCPU)"
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "Fargate task memory in MiB (must match Fargate CPU/memory matrix)"
  type        = number
  default     = 512
}

variable "desired_count" {
  description = "Desired number of running ECS Fargate tasks"
  type        = number
  default     = 2
}

variable "log_group_name" {
  description = "CloudWatch Log Group name for container stdout/stderr"
  type        = string
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days"
  type        = number
  default     = 30
}

variable "log_level" {
  description = "Application LOG_LEVEL environment variable"
  type        = string
  default     = "INFO"
}

variable "enable_container_insights" {
  description = "Enable ECS Container Insights metrics on the cluster"
  type        = bool
  default     = true
}

variable "enable_ecs_exec" {
  description = "Enable AWS ECS Exec for emergency interactive debugging"
  type        = bool
  default     = false
}

variable "private_subnet_ids" {
  description = "Private subnet IDs where Fargate tasks run"
  type        = list(string)
}

variable "ecs_security_group_id" {
  description = "Security group ID attached to ECS tasks"
  type        = string
}

variable "target_group_arn" {
  description = "ALB target group ARN associated with the ECS service"
  type        = string
}

variable "alb_listener_arns" {
  description = "ALB listener ARNs referenced to enforce creation ordering before ECS service"
  type        = list(string)
  default     = []
}

variable "task_execution_role_arn" {
  description = "IAM role ARN used by ECS agent to pull images and fetch secrets"
  type        = string
}

variable "task_role_arn" {
  description = "IAM role ARN assumed by the running application container"
  type        = string
}

variable "db_secret_arn" {
  description = "Secrets Manager ARN storing RDS database credentials"
  type        = string
}

variable "db_secret_version_id" {
  description = "Secrets Manager version ID ensuring secret values exist before ECS task starts"
  type        = string
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for CloudWatch Log Group encryption"
  type        = string
  default     = null
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
