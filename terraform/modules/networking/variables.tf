variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "aws_region" {
  description = "AWS region used for VPC endpoint service names"
  type        = string
}

variable "vpc_cidr" {
  description = "IPv4 CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "az_count" {
  description = "Number of Availability Zones across which subnets are provisioned"
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2 && var.az_count <= 3
    error_message = "az_count must be 2 or 3 for multi-AZ availability."
  }
}

variable "nat_gateway_mode" {
  description = "NAT Gateway strategy: 'single' (cost-conscious), 'per_az' (HA production), or 'none' (requires VPC endpoints)"
  type        = string
  default     = "single"

  validation {
    condition     = contains(["single", "per_az", "none"], var.nat_gateway_mode)
    error_message = "nat_gateway_mode must be 'single', 'per_az', or 'none'."
  }
}

variable "enable_vpc_endpoints" {
  description = "Provision PrivateLink interface endpoints for ECR, CloudWatch Logs, and Secrets Manager"
  type        = bool
  default     = false
}

variable "app_port" {
  description = "Container HTTP port exposed by ECS tasks"
  type        = number
  default     = 8000
}

variable "db_port" {
  description = "PostgreSQL TCP port"
  type        = number
  default     = 5432
}

variable "allow_http_ingress_cidrs" {
  description = "CIDR blocks permitted to reach the internet-facing ALB on ports 80 and 443"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "tags" {
  description = "Common tags applied to all networking resources"
  type        = map(string)
  default     = {}
}
