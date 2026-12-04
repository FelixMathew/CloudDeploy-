variable "project_name" {
  description = "Short project slug used for resource naming (lowercase alphanumeric and hyphens)"
  type        = string
  default     = "clouddeploy"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,18}$", var.project_name))
    error_message = "project_name must start with a letter and be 2-19 lowercase alphanumeric/hyphen characters."
  }
}

variable "environment" {
  description = "Deployment environment name (dev, staging, prod)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "aws_region" {
  description = "Target AWS region"
  type        = string
  default     = "us-east-1"
}

variable "github_repository" {
  description = "GitHub repository slug (owner/repo) trusted via OIDC"
  type        = string
  default     = "FelixMathew/CloudDeploy-"
}

variable "github_branch" {
  description = "Branch allowed to deploy via GitHub Actions OIDC"
  type        = string
  default     = "main"
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC provider in AWS IAM (set false if account already has one)"
  type        = bool
  default     = true
}

variable "existing_github_oidc_provider_arn" {
  description = "ARN of existing GitHub OIDC provider when create_github_oidc_provider is false"
  type        = string
  default     = null
}

# Networking
variable "vpc_cidr" {
  description = "CIDR block for the custom VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "az_count" {
  description = "Number of Availability Zones to span"
  type        = number
  default     = 2
}

variable "nat_gateway_mode" {
  description = "NAT Gateway topology: 'single' (cost-conscious), 'per_az' (HA), or 'none'"
  type        = string
  default     = "single"
}

variable "enable_vpc_endpoints" {
  description = "Provision PrivateLink interface endpoints for ECR, Logs, and Secrets Manager"
  type        = bool
  default     = false
}

variable "allow_http_ingress_cidrs" {
  description = "CIDRs permitted to reach the internet-facing ALB"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

# ECR & ECS
variable "container_port" {
  description = "Container HTTP listening port"
  type        = number
  default     = 8000
}

variable "container_image" {
  description = "Optional explicit container image URI; defaults to ECR repo URI + image_tag"
  type        = string
  default     = null
}

variable "image_tag" {
  description = "Initial immutable image tag deployed by Terraform before CI/CD takes over"
  type        = string
  default     = "v1.0.0"
}

variable "task_cpu" {
  description = "ECS Fargate CPU units"
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "ECS Fargate memory in MiB"
  type        = number
  default     = 512
}

variable "ecs_desired_count" {
  description = "Desired number of Fargate tasks"
  type        = number
  default     = 2
}

variable "log_level" {
  description = "Application LOG_LEVEL"
  type        = string
  default     = "INFO"
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 30
}

variable "enable_ecs_exec" {
  description = "Enable AWS ECS Exec for emergency shell access"
  type        = bool
  default     = false
}

variable "ecr_force_delete" {
  description = "Allow destroying non-empty ECR repository (true for dev, false for prod)"
  type        = bool
  default     = false
}

# ALB / TLS
variable "acm_certificate_arn" {
  description = "Optional ACM certificate ARN for HTTPS (443) and HTTP->HTTPS redirect"
  type        = string
  default     = null
}

variable "alb_deletion_protection" {
  description = "Enable deletion protection on ALB"
  type        = bool
  default     = false
}

# RDS PostgreSQL
variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "clouddeploy"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "clouddeploy_admin"
}

variable "rds_instance_class" {
  description = "RDS PostgreSQL instance class"
  type        = string
  default     = "db.t4g.micro"
}

variable "rds_allocated_storage" {
  description = "Initial RDS storage in GiB"
  type        = number
  default     = 20
}

variable "rds_max_allocated_storage" {
  description = "Maximum RDS autoscaling storage in GiB"
  type        = number
  default     = 100
}

variable "rds_multi_az" {
  description = "Enable Multi-AZ standby replica for RDS"
  type        = bool
  default     = false
}

variable "rds_backup_retention_period" {
  description = "RDS automated backup retention period in days"
  type        = number
  default     = 7
}

variable "rds_deletion_protection" {
  description = "Protect RDS instance from accidental deletion"
  type        = bool
  default     = false
}

variable "rds_skip_final_snapshot" {
  description = "Skip final RDS snapshot on destroy (false recommended for production)"
  type        = bool
  default     = true
}

variable "secret_recovery_window_days" {
  description = "Secrets Manager recovery window in days"
  type        = number
  default     = 7
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for encrypting ECR, RDS, Secrets Manager, CloudWatch Logs, and SNS"
  type        = string
  default     = null
}

# Monitoring
variable "alarm_email" {
  description = "Optional email address for CloudWatch SNS alarm notifications"
  type        = string
  default     = null
}

variable "extra_tags" {
  description = "Additional user-defined resource tags"
  type        = map(string)
  default     = {}
}
