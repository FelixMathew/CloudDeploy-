# CloudDeploy Security Architecture & Hardening Checklist

CloudDeploy implements defense-in-depth across network isolation, identity federation, secrets management, container runtime, and CI/CD pipelines.

## 1. Network Segmentation & Security Group Matrix

| Security Group | Inbound Rules | Outbound Rules |
| :--- | :--- | :--- |
| **ALB SG** (`alb-sg`) | TCP `80`, `443` from `var.allow_http_ingress_cidrs` (default `0.0.0.0/0`) | TCP `8000` **only** to `ecs-tasks-sg` |
| **ECS Tasks SG** (`ecs-tasks-sg`) | TCP `8000` **only** from `alb-sg` | TCP `5432` **only** to `rds-sg`; TCP `443` for ECR, Logs, Secrets Manager |
| **RDS SG** (`rds-sg`) | TCP `5432` **only** from `ecs-tasks-sg` | None (zero outbound rules) |
| **VPC Endpoints SG** (`vpce-sg`, optional) | TCP `443` **only** from `ecs-tasks-sg` | None |

Key network controls:
- ECS Fargate tasks run strictly in private subnets (`assign_public_ip = false`).
- RDS PostgreSQL runs in isolated private DB subnets with `publicly_accessible = false` and no route to the Internet Gateway or NAT Gateway.
- ALB enables `drop_invalid_header_fields = true` to mitigate HTTP request smuggling.

## 2. Identity & Least-Privilege IAM

| Role | Trusted Principal | Allowed Actions (Scoped) |
| :--- | :--- | :--- |
| **ECS Task Execution Role** | `ecs-tasks.amazonaws.com` (conditioned on `aws:SourceAccount`) | `ecr:GetAuthorizationToken` (`*`), ECR pull on the single app repository ARN, `logs:CreateLogStream`/`PutLogEvents` on `/ecs/<prefix>:*`, `secretsmanager:GetSecretValue` on the single RDS secret ARN, optional `kms:Decrypt`. |
| **ECS Task Role** | `ecs-tasks.amazonaws.com` (conditioned on `aws:SourceAccount`) | `cloudwatch:PutMetricData` conditioned strictly on `cloudwatch:namespace = "<prefix>/Application"`. No access to S3, IAM, RDS API, or Secrets Manager APIs. |
| **GitHub Deploy Role** | `token.actions.githubusercontent.com` OIDC (`aud = sts.amazonaws.com`, `sub = repo:FelixMathew/CloudDeploy-:ref:refs/heads/main` or `environment:*`) | ECR push/pull on the single app repository ARN, ECS task definition registration, `ecs:UpdateService`/`DescribeServices` scoped to the exact cluster/service ARN, `iam:PassRole` scoped strictly to the two ECS roles (`iam:PassedToService = ecs-tasks.amazonaws.com`). |

## 3. Secrets & Encryption Controls

- **Zero Long-Lived CI/CD Keys:** GitHub Actions uses short-lived OIDC federation tokens via `aws-actions/configure-aws-credentials@v4`.
- **Automatic Credential Generation:** RDS master password is generated dynamically via Terraform `random_password` and stored in AWS Secrets Manager (`aws_secretsmanager_secret_version`).
- **Runtime Secret Injection:** ECS agent resolves `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, and `DB_PASSWORD` at container startup via `secrets` (`valueFrom` JSON key mapping), keeping credentials out of plaintext task definition `environment` variables and source code.
- **Encryption at Rest:**
  - RDS GP3 storage encrypted (`storage_encrypted = true`).
  - ECR repository encrypted (`AES256` default or optional customer-managed `kms_key_arn`).
  - Secrets Manager and CloudWatch Log Group support optional customer-managed `kms_key_arn`.
- **Encryption in Transit:**
  - RDS parameter group enforces `rds.force_ssl = "1"`.
  - ECS injects `DB_SSLMODE=require` so SQLAlchemy/psycopg2 always negotiates TLS with RDS.
  - ALB supports TLS 1.3 (`ELBSecurityPolicy-TLS13-1-2-2021-06`) and automatic `80 -> 443` `HTTP 301` redirection when `acm_certificate_arn` is provided.

## 4. Container & Supply-Chain Security

- **Minimal Base Image:** Multi-stage `Dockerfile` built on `python:3.11-slim-bookworm` without compilers, `curl`, or build tools in the final runtime stage.
- **Non-Root Execution:** Container runs under dedicated UID/GID `10001` (`appuser`) enforced in both `Dockerfile` (`USER appuser`) and ECS Task Definition (`user = "10001:10001"`).
- **Immutable Tags:** ECR enforces `image_tag_mutability = "IMMUTABLE"`, preventing tag overwrites; deployments tag images with `sha-<short-commit>`.
- **Automated Vulnerability Scanning:**
  - Pre-push Trivy image scan in GitHub Actions (`.github/workflows/ci.yml` and `deploy.yml`) failing builds on `CRITICAL` or `HIGH` unpatched/fixed CVEs (`ignore-unfixed: true`).
  - ECR `scan_on_push = true` enabled server-side.
- **Static Code & Hygiene Gates:** Ruff security rules (`S` / Bandit rules), Mypy type checking, and `scripts/validate_repo.py` scan for accidental secret patterns and forbidden state files.

## 5. Production-Readiness Hardening Checklist

Before serving production customer traffic, complete the following additional items:

- [ ] Provision an ACM TLS certificate and set `acm_certificate_arn` so all external traffic uses HTTPS and HTTP redirects to 443.
- [ ] Configure a remote Terraform S3 backend with bucket versioning, KMS encryption, public access block, and DynamoDB state locking (`terraform/backend.tf.example`).
- [ ] Set `nat_gateway_mode = "per_az"` for Multi-AZ egress resilience (or `enable_vpc_endpoints = true`).
- [ ] Enable `rds_multi_az = true`, `rds_deletion_protection = true`, `rds_skip_final_snapshot = false`, and `alb_deletion_protection = true`.
- [ ] Provide a customer-managed KMS key (`var.kms_key_arn`) with automatic key rotation enabled for RDS, Secrets Manager, CloudWatch Logs, ECR, and SNS.
- [ ] Enable ALB access logs (`access_logs_bucket`) and VPC Flow Logs for security forensics.
- [ ] Attach AWS WAFv2 WebACL to the ALB (`AWSManagedRulesCommonRuleSet`, rate limiting).
- [ ] Set `alarm_email` to route CloudWatch alarms to an on-call email or PagerDuty/Slack SNS endpoint.
- [ ] Enable GitHub branch protection on `main` requiring passing CI checks (`python-quality`, `terraform-validate`, `docker-and-scan`) and PR review before merge.
- [ ] Consider mounting an ephemeral `/tmp` volume and setting `readonlyRootFilesystem = true` on the ECS container definition.
