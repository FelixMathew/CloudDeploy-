variable "name_prefix" {
  description = "Resource naming prefix"
  type        = string
}

variable "db_name" {
  description = "Initial PostgreSQL database name"
  type        = string
  default     = "clouddeploy"
}

variable "db_username" {
  description = "Master database username"
  type        = string
  default     = "clouddeploy_admin"
}

variable "db_port" {
  description = "PostgreSQL TCP port"
  type        = number
  default     = 5432
}

variable "engine_version" {
  description = "PostgreSQL engine version"
  type        = string
  default     = "16.4"
}

variable "parameter_group_family" {
  description = "RDS DB parameter group family matching engine_version"
  type        = string
  default     = "postgres16"
}

variable "instance_class" {
  description = "RDS instance size"
  type        = string
  default     = "db.t4g.micro"
}

variable "allocated_storage" {
  description = "Initial encrypted storage in GiB"
  type        = number
  default     = 20
}

variable "max_allocated_storage" {
  description = "Upper limit in GiB for storage autoscaling"
  type        = number
  default     = 100
}

variable "db_subnet_ids" {
  description = "Private DB subnet IDs for DB subnet group"
  type        = list(string)
}

variable "rds_security_group_id" {
  description = "Security group ID permitting traffic only from ECS tasks"
  type        = string
}

variable "multi_az" {
  description = "Enable synchronous Multi-AZ standby replica"
  type        = bool
  default     = false
}

variable "backup_retention_period" {
  description = "Automated backup retention window in days"
  type        = number
  default     = 7
}

variable "deletion_protection" {
  description = "Protect RDS instance from accidental deletion"
  type        = bool
  default     = false
}

variable "skip_final_snapshot" {
  description = "Skip final DB snapshot on destroy (set false for production)"
  type        = bool
  default     = true
}

variable "secret_recovery_window_days" {
  description = "Secrets Manager deletion recovery window in days (0 for immediate deletion in dev)"
  type        = number
  default     = 7
}

variable "kms_key_arn" {
  description = "Optional customer-managed KMS key ARN for RDS and Secrets Manager encryption"
  type        = string
  default     = null
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
