output "ecs_task_execution_role_arn" {
  description = "ARN of the ECS Task Execution Role"
  value       = aws_iam_role.ecs_task_execution.arn
}

output "ecs_task_role_arn" {
  description = "ARN of the ECS Application Task Role"
  value       = aws_iam_role.ecs_task.arn
}

output "github_oidc_provider_arn" {
  description = "ARN of the GitHub Actions OIDC provider"
  value       = local.github_oidc_provider_arn
}

output "github_deploy_role_arn" {
  description = "ARN of the IAM role assumed by GitHub Actions during deployments"
  value       = try(aws_iam_role.github_deploy[0].arn, null)
}
