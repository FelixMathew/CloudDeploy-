variable "repository_name" {
  description = "Name of the Amazon ECR repository"
  type        = string
}

variable "image_tag_mutability" {
  description = "Tag mutability setting for the repository (IMMUTABLE recommended)"
  type        = string
  default     = "IMMUTABLE"

  validation {
    condition     = contains(["MUTABLE", "IMMUTABLE"], var.image_tag_mutability)
    error_message = "image_tag_mutability must be MUTABLE or IMMUTABLE."
  }
}

variable "scan_on_push" {
  description = "Automatically scan container images for vulnerabilities on push"
  type        = bool
  default     = true
}

variable "max_image_count" {
  description = "Maximum number of tagged images retained by lifecycle policy"
  type        = number
  default     = 15
}

variable "untagged_expire_days" {
  description = "Days before untagged dangling images are expired"
  type        = number
  default     = 7
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for ECR encryption (defaults to AES256)"
  type        = string
  default     = null
}

variable "force_delete" {
  description = "Allow repository deletion even when it still contains images"
  type        = bool
  default     = false
}

variable "tags" {
  description = "Common resource tags"
  type        = map(string)
  default     = {}
}
