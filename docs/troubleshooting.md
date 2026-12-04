# Troubleshooting

## 1. ECS Task Fails with `CannotPullContainerError`

- **Empty ECR repository on first apply:** ECS tries to pull `${ecr_repository_url}:${var.image_tag}` (`v1.0.0`). Push the initial image after applying `-target=module.ecr` (see [docs/deployment.md](deployment.md)).
- **No private subnet egress:** If `nat_gateway_mode = "none"`, set `enable_vpc_endpoints = true` so Fargate tasks can reach `ecr.api`, `ecr.dkr`, and S3.

## 2. ECS Task Fails with `ResourceInitializationError`

- Usually indicates the ECS agent cannot reach Secrets Manager (`443`) from private subnets. Check the private route table (NAT Gateway or `secretsmanager` VPC endpoint).
- Verify the task execution role includes `secretsmanager:GetSecretValue` for the secret ARN.

## 3. ALB Returns `502` or `503`

- Check target health in **EC2 -> Target Groups -> Targets** and container logs in `/ecs/<project>-<env>`.
- Verify the container is listening on `0.0.0.0:8000` and `/health` returns `200`.
- Remember `/health` reports process liveness (`200`), while `/ready` checks PostgreSQL (`503` if DB is unreachable).

## 4. `/ready` Returns `503`

- **RDS still initializing:** Initial RDS creation takes several minutes. Wait until RDS status is `available`.
- **TLS enforcement mismatch:** The RDS parameter group sets `rds.force_ssl = "1"`. Confirm `DB_SSLMODE=require` is set on the ECS container.
- **Security group rule:** Verify `rds-sg` permits TCP `5432` from `ecs-tasks-sg`.

## 5. GitHub Actions OIDC Failure (`Not authorized to perform sts:AssumeRoleWithWebIdentity`)

- Confirm `var.github_repository` matches exact repository casing (`FelixMathew/CloudDeploy-`).
- Confirm the deploy is running from `var.github_branch` (`main`) or a GitHub Environment.
- Verify `AWS_DEPLOY_ROLE_ARN` in GitHub Repository Variables matches `terraform output -raw github_deploy_role_arn`.

## 6. `ImageTagAlreadyExistsException` on ECR Push

- ECR uses `IMMUTABLE` tags (`sha-<7chars>`). Push a new commit rather than overwriting an existing tag.

## 7. `terraform destroy` Fails

- **ECR `RepositoryNotEmptyException`:** Set `ecr_force_delete = true` for dev or delete images before destroying prod.
- **Deletion protection enabled:** Set `alb_deletion_protection = false` and `rds_deletion_protection = false` and apply before running `terraform destroy`.

## 8. ECS Deployment Circuit Breaker Rolls Back

Inspect the stopped task reason under **ECS -> Cluster -> Service -> Deployments / Events** and query recent error logs in CloudWatch Logs Insights:

```text
fields @timestamp, level, message, error_type, request_id
| filter level = "ERROR" or level = "CRITICAL"
| sort @timestamp desc
| limit 50
```
