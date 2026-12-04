variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "vpc_id" {
  description = "VPC identifier where the target group resides"
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnet IDs across multiple AZs for the internet-facing ALB"
  type        = list(string)
}

variable "alb_security_group_id" {
  description = "Security group ID attached to the ALB"
  type        = string
}

variable "container_port" {
  description = "Target container port receiving forwarded HTTP traffic"
  type        = number
  default     = 8000
}

variable "health_check_path" {
  description = "HTTP endpoint path evaluated by ALB target health checks"
  type        = string
  default     = "/health"
}

variable "acm_certificate_arn" {
  description = "Optional ACM certificate ARN; when provided, enables HTTPS on 443 and redirects HTTP 80 -> 443"
  type        = string
  default     = null
}

variable "ssl_policy" {
  description = "TLS security policy for the HTTPS listener"
  type        = string
  default     = "ELBSecurityPolicy-TLS13-1-2-2021-06"
}

variable "enable_deletion_protection" {
  description = "Protect ALB from accidental deletion"
  type        = bool
  default     = false
}

variable "access_logs_bucket" {
  description = "Optional S3 bucket name for ALB access logs"
  type        = string
  default     = null
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
