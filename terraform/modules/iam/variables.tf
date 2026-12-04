variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "aws_region" {
  description = "AWS deployment region"
  type        = string
}

variable "ecr_repository_arn" {
  description = "ARN of the application ECR repository"
  type        = string
}

variable "db_secret_arn" {
  description = "ARN of the Secrets Manager secret holding RDS credentials"
  type        = string
}

variable "log_group_name" {
  description = "CloudWatch Log Group name for ECS task logs"
  type        = string
}

variable "ecs_cluster_name" {
  description = "ECS cluster name used to scope CI/CD deployment permissions"
  type        = string
}

variable "ecs_service_name" {
  description = "ECS service name used to scope CI/CD deployment permissions"
  type        = string
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN used for encrypting secrets or logs"
  type        = string
  default     = null
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC identity provider in this AWS account (set false if one already exists)"
  type        = bool
  default     = true
}

variable "existing_github_oidc_provider_arn" {
  description = "ARN of an existing GitHub Actions OIDC provider if create_github_oidc_provider is false"
  type        = string
  default     = null
}

variable "github_repository" {
  description = "GitHub repository in 'owner/repo' format allowed to assume the deploy role"
  type        = string
}

variable "github_branch" {
  description = "Primary branch permitted to trigger deployments via OIDC"
  type        = string
  default     = "main"
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
