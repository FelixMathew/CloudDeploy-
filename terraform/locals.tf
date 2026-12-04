locals {
  name_prefix      = "${var.project_name}-${var.environment}"
  ecs_cluster_name = "${local.name_prefix}-cluster"
  ecs_service_name = "${local.name_prefix}-service"
  log_group_name   = "/ecs/${local.name_prefix}"
  ecr_repo_name    = "${var.project_name}-${var.environment}-api"

  resolved_container_image = (
    var.container_image != null && var.container_image != ""
    ? var.container_image
    : "${module.ecr.repository_url}:${var.image_tag}"
  )

  common_tags = merge(
    {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      Repository  = "https://github.com/${var.github_repository}"
    },
    var.extra_tags,
  )
}
