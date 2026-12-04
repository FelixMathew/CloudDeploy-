output "vpc_id" {
  description = "Provisioned VPC ID"
  value       = module.networking.vpc_id
}

output "alb_dns_name" {
  description = "Public DNS name of the Application Load Balancer"
  value       = module.alb.alb_dns_name
}

output "application_url" {
  description = "Base URL to reach the deployed CloudDeploy service"
  value       = module.alb.https_enabled ? "https://${module.alb.alb_dns_name}" : "http://${module.alb.alb_dns_name}"
}

output "ecr_repository_url" {
  description = "Amazon ECR repository URI"
  value       = module.ecr.repository_url
}

output "ecr_repository_name" {
  description = "Amazon ECR repository name"
  value       = module.ecr.repository_name
}

output "ecs_cluster_name" {
  description = "Amazon ECS cluster name"
  value       = module.ecs.cluster_name
}

output "ecs_service_name" {
  description = "Amazon ECS service name"
  value       = module.ecs.service_name
}

output "ecs_task_definition_family" {
  description = "ECS task definition family used by CI/CD deployments"
  value       = module.ecs.task_definition_family
}

output "rds_endpoint" {
  description = "Private RDS PostgreSQL endpoint"
  value       = module.rds.db_endpoint
}

output "db_secret_arn" {
  description = "Secrets Manager ARN storing RDS database credentials"
  value       = module.rds.secret_arn
}

output "github_deploy_role_arn" {
  description = "IAM Role ARN to configure in GitHub Repository Variables (AWS_DEPLOY_ROLE_ARN)"
  value       = module.iam.github_deploy_role_arn
}

output "cloudwatch_dashboard_name" {
  description = "CloudWatch observability dashboard name"
  value       = module.monitoring.dashboard_name
}

output "cloudwatch_log_group" {
  description = "CloudWatch Log Group storing structured JSON ECS logs"
  value       = module.ecs.log_group_name
}

output "sns_alarm_topic_arn" {
  description = "Optional SNS topic ARN for CloudWatch alarm notifications"
  value       = module.monitoring.sns_topic_arn
}
