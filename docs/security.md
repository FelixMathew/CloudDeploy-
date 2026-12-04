# Security Architecture

## 1. Network Segmentation

| Security Group | Inbound | Outbound |
| :--- | :--- | :--- |
| `alb-sg` | TCP `80`, `443` from `var.allow_http_ingress_cidrs` | TCP `8000` to `ecs-tasks-sg` only |
| `ecs-tasks-sg` | TCP `8000` from `alb-sg` only | TCP `5432` to `rds-sg`; TCP `443` for ECR, CloudWatch Logs, and Secrets Manager |
| `rds-sg` | TCP `5432` from `ecs-tasks-sg` only | None |
| `vpce-sg` (optional) | TCP `443` from `ecs-tasks-sg` only | None |

- ECS Fargate tasks run in private subnets with `assign_public_ip = false`.
- RDS PostgreSQL runs in isolated DB subnets with `publicly_accessible = false` and no Internet Gateway or NAT route.
- ALB sets `drop_invalid_header_fields = true`.

## 2. IAM Roles

- **ECS Task Execution Role:** Scoped to `ecr:GetAuthorizationToken` (`*`), ECR layer/image pull on the single repository ARN, CloudWatch `logs:CreateLogStream` and `logs:PutLogEvents` on `/ecs/<name_prefix>:*`, `secretsmanager:GetSecretValue` on the RDS secret ARN, and optional `kms:Decrypt`.
- **ECS Task Role:** Separate runtime role with no AWS API permissions attached by default.
- **GitHub Deploy Role:** Assumes role via `sts:AssumeRoleWithWebIdentity` restricted to `token.actions.githubusercontent.com:aud = sts.amazonaws.com` and `sub` matching the configured repository/branch/environment. Grants ECR push on the single repository ARN, ECS task definition registration, `ecs:UpdateService`/`DescribeServices` on the single cluster/service ARN, and `iam:PassRole` restricted to the two ECS roles (`iam:PassedToService = ecs-tasks.amazonaws.com`).

## 3. Secrets and Encryption

- No AWS access keys or database passwords exist in the repository or GitHub Secrets.
- Terraform generates the RDS password using `random_password` and writes connection details to Secrets Manager (`aws_secretsmanager_secret_version`).
- ECS resolves `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, and `DB_PASSWORD` via `secrets` (`valueFrom`) at container launch rather than plaintext `environment` variables.
- RDS encrypts storage at rest (`storage_encrypted = true`) and enforces TLS in transit (`rds.force_ssl = "1"` paired with `DB_SSLMODE=require`).
- ECR encrypts repositories (`AES256` or optional `kms_key_arn`).

## 4. Container and CI/CD Controls

- `Dockerfile` runs as non-root `appuser` (UID `10001`), also enforced in the ECS task definition (`user = "10001:10001"`).
- ECR enforces `image_tag_mutability = "IMMUTABLE"`, and `deploy.yml` tags images as `sha-<short_sha>`.
- `ci.yml` and `deploy.yml` fail on `CRITICAL` or `HIGH` fixed CVEs reported by Trivy (`ignore-unfixed: true`).
- Third-party GitHub Actions are pinned to commit SHAs, and `id-token: write` permission is limited to jobs that assume AWS roles.

## 5. Pre-Production Hardening Items

Before using this stack for real production traffic:
- Attach an ACM certificate (`acm_certificate_arn`) and restrict HTTP ingress or enforce HTTPS.
- Configure remote Terraform state in S3 with encryption, versioning, public access block, and DynamoDB locking (`terraform/backend.tf.example`).
- Set `nat_gateway_mode = "per_az"` (or `enable_vpc_endpoints = true`), `rds_multi_az = true`, `rds_deletion_protection = true`, `rds_skip_final_snapshot = false`, and `alb_deletion_protection = true`.
- Enable ALB access logs (`access_logs_bucket`), VPC Flow Logs, AWS WAFv2 on the ALB, and `alarm_email`.
- Protect `main` in GitHub with required CI checks (`python-quality`, `terraform-validate`, `docker-and-scan`) and pull request reviews.
