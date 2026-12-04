output "application_url" {
  description = "Dev application endpoint URL"
  value       = module.alb.https_enabled ? "https://${module.alb.alb_dns_name}" : "http://${module.alb.alb_dns_name}"
}

output "ecr_repository_url" {
  description = "Dev ECR repository URI"
  value       = module.ecr.repository_url
}

output "ecs_cluster_name" {
  description = "Dev ECS cluster name"
  value       = module.ecs.cluster_name
}

output "ecs_service_name" {
  description = "Dev ECS service name"
  value       = module.ecs.service_name
}

output "ecs_task_definition_family" {
  description = "Dev ECS task definition family"
  value       = module.ecs.task_definition_family
}

output "github_deploy_role_arn" {
  description = "GitHub Actions OIDC deploy role ARN"
  value       = module.iam.github_deploy_role_arn
}

output "cloudwatch_dashboard_name" {
  description = "CloudWatch dashboard name"
  value       = module.monitoring.dashboard_name
}
