variable "project_name" {
  description = "Short project slug used for resource naming"
  type        = string
  default     = "clouddeploy"
}

variable "aws_region" {
  description = "Target AWS region"
  type        = string
  default     = "us-east-1"
}

variable "github_repository" {
  description = "GitHub repository slug (owner/repo)"
  type        = string
  default     = "FelixMathew/CloudDeploy-"
}

variable "github_branch" {
  description = "Branch allowed to deploy via OIDC"
  type        = string
  default     = "main"
}

variable "create_github_oidc_provider" {
  description = "Create GitHub Actions OIDC identity provider"
  type        = bool
  default     = true
}

variable "existing_github_oidc_provider_arn" {
  description = "Existing OIDC provider ARN when create_github_oidc_provider is false"
  type        = string
  default     = null
}

variable "nat_gateway_mode" {
  description = "Cost-conscious default 'single' NAT Gateway (set 'none' with enable_vpc_endpoints=true to eliminate NAT Gateway hourly charges)"
  type        = string
  default     = "single"
}

variable "enable_vpc_endpoints" {
  description = "Enable interface VPC endpoints for private AWS service access"
  type        = bool
  default     = false
}

variable "container_image" {
  description = "Optional explicit container image URI"
  type        = string
  default     = null
}

variable "image_tag" {
  description = "Initial ECR image tag"
  type        = string
  default     = "v1.0.0"
}

variable "ecs_desired_count" {
  description = "Number of dev Fargate tasks"
  type        = number
  default     = 1
}

variable "acm_certificate_arn" {
  description = "Optional ACM certificate ARN for HTTPS"
  type        = string
  default     = null
}

variable "alarm_email" {
  description = "Optional email for CloudWatch SNS alarms"
  type        = string
  default     = null
}
