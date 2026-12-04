module "networking" {
  source = "./modules/networking"

  name_prefix              = local.name_prefix
  aws_region               = var.aws_region
  vpc_cidr                 = var.vpc_cidr
  az_count                 = var.az_count
  nat_gateway_mode         = var.nat_gateway_mode
  enable_vpc_endpoints     = var.enable_vpc_endpoints
  app_port                 = var.container_port
  allow_http_ingress_cidrs = var.allow_http_ingress_cidrs
  tags                     = local.common_tags
}

module "ecr" {
  source = "./modules/ecr"

  repository_name      = local.ecr_repo_name
  image_tag_mutability = "IMMUTABLE"
  scan_on_push         = true
  kms_key_arn          = var.kms_key_arn
  force_delete         = var.ecr_force_delete
  tags                 = local.common_tags
}

module "rds" {
  source = "./modules/rds"

  name_prefix                 = local.name_prefix
  db_name                     = var.db_name
  db_username                 = var.db_username
  instance_class              = var.rds_instance_class
  allocated_storage           = var.rds_allocated_storage
  max_allocated_storage       = var.rds_max_allocated_storage
  db_subnet_ids               = module.networking.private_db_subnet_ids
  rds_security_group_id       = module.networking.rds_security_group_id
  multi_az                    = var.rds_multi_az
  backup_retention_period     = var.rds_backup_retention_period
  deletion_protection         = var.rds_deletion_protection
  skip_final_snapshot         = var.rds_skip_final_snapshot
  secret_recovery_window_days = var.secret_recovery_window_days
  kms_key_arn                 = var.kms_key_arn
  tags                        = local.common_tags
}

module "alb" {
  source = "./modules/alb"

  name_prefix                = local.name_prefix
  vpc_id                     = module.networking.vpc_id
  public_subnet_ids          = module.networking.public_subnet_ids
  alb_security_group_id      = module.networking.alb_security_group_id
  container_port             = var.container_port
  health_check_path          = "/health"
  acm_certificate_arn        = var.acm_certificate_arn
  enable_deletion_protection = var.alb_deletion_protection
  tags                       = local.common_tags
}

module "iam" {
  source = "./modules/iam"

  name_prefix                       = local.name_prefix
  aws_region                        = var.aws_region
  ecr_repository_arn                = module.ecr.repository_arn
  db_secret_arn                     = module.rds.secret_arn
  log_group_name                    = local.log_group_name
  ecs_cluster_name                  = local.ecs_cluster_name
  ecs_service_name                  = local.ecs_service_name
  kms_key_arn                       = var.kms_key_arn
  create_github_oidc_provider       = var.create_github_oidc_provider
  existing_github_oidc_provider_arn = var.existing_github_oidc_provider_arn
  github_repository                 = var.github_repository
  github_branch                     = var.github_branch
  tags                              = local.common_tags
}

module "ecs" {
  source = "./modules/ecs"

  name_prefix             = local.name_prefix
  app_name                = "CloudDeploy"
  environment             = var.environment
  aws_region              = var.aws_region
  cluster_name            = local.ecs_cluster_name
  service_name            = local.ecs_service_name
  container_image         = local.resolved_container_image
  container_port          = var.container_port
  task_cpu                = var.task_cpu
  task_memory             = var.task_memory
  desired_count           = var.ecs_desired_count
  log_group_name          = local.log_group_name
  log_retention_days      = var.log_retention_days
  log_level               = var.log_level
  enable_ecs_exec         = var.enable_ecs_exec
  private_subnet_ids      = module.networking.private_app_subnet_ids
  ecs_security_group_id   = module.networking.ecs_security_group_id
  target_group_arn        = module.alb.target_group_arn
  alb_listener_arns       = module.alb.listener_arns
  task_execution_role_arn = module.iam.ecs_task_execution_role_arn
  task_role_arn           = module.iam.ecs_task_role_arn
  db_secret_arn           = module.rds.secret_arn
  db_secret_version_id    = module.rds.secret_version_id
  kms_key_arn             = var.kms_key_arn
  tags                    = local.common_tags
}

module "monitoring" {
  source = "./modules/monitoring"

  name_prefix             = local.name_prefix
  aws_region              = var.aws_region
  ecs_cluster_name        = module.ecs.cluster_name
  ecs_service_name        = module.ecs.service_name
  log_group_name          = module.ecs.log_group_name
  alb_arn_suffix          = module.alb.alb_arn_suffix
  target_group_arn_suffix = module.alb.target_group_arn_suffix
  rds_instance_id         = module.rds.db_instance_id
  alarm_email             = var.alarm_email
  kms_key_arn             = var.kms_key_arn
  tags                    = local.common_tags
}
