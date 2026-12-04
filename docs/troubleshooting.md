# CloudDeploy Troubleshooting Guide

Operational runbooks for common issues across local Docker runs, Terraform provisioning, GitHub Actions OIDC, ECS Fargate deployments, ALB health checks, and RDS connectivity.

## 1. ECS Task Fails to Start (`CannotPullContainerError`)

**Symptom:** ECS tasks stop during provisioning with `CannotPullContainerError: pull image manifest has been retried...` or `image not found`.

**Causes & Fixes:**
1. **Empty ECR Repository on Initial Provisioning:** Terraform defaults to pulling `${ecr_repository_url}:${var.image_tag}` (`v1.0.0`). If you ran `terraform apply` before pushing the initial Docker image, ECR has no image yet.
   - **Fix:** Push the initial `v1.0.0` image to ECR (see `docs/deployment.md` Section 4.3) or push a commit to `main` to trigger `.github/workflows/deploy.yml`.
2. **Missing Outbound Route from Private Subnet:** If `nat_gateway_mode = "none"` without `enable_vpc_endpoints = true`, private ECS tasks cannot reach ECR.
   - **Fix:** Set `nat_gateway_mode = "single"` (or `per_az`), or set `enable_vpc_endpoints = true` to create PrivateLink endpoints for `ecr.api`, `ecr.dkr`, and S3 Gateway.

## 2. ECS Task Fails (`ResourceInitializationError: unable to pull secrets`)

**Symptom:** ECS task stops before container start with `unable to pull secrets or registry auth: execution resource retrieval failed`.

**Causes & Fixes:**
1. **Private Subnet Egress Blocked:** ECS agent needs HTTPS (`443`) access to `secretsmanager.<region>.amazonaws.com`. Verify NAT Gateway route or `secretsmanager` VPC endpoint exists.
2. **Secrets Manager Value Missing:** Ensure `aws_secretsmanager_secret_version` finished creating before ECS starts (the root configuration wires `db_secret_version_id` to guarantee ordering).

## 3. ALB Returns `502 Bad Gateway` or `503 Service Temporarily Unavailable`

**Symptom:** Browser or `curl` against ALB DNS returns HTTP 502 or 503.

**Checklist:**
1. Check target group health in AWS Console (**EC2 → Target Groups → Targets**).
2. Inspect ECS task logs in CloudWatch Log Group `/ecs/clouddeploy-<env>`.
3. Verify the container listens on `0.0.0.0:8000` (not `127.0.0.1:8000`) and ALB health check targets `/health` with matcher `200`.
4. Remember `/health` returns `200` for process liveness even if DB initialization is delayed, whereas `/ready` returns `503` when PostgreSQL is unreachable.

## 4. `/ready` Endpoint Returns `503` (`not_ready`)

**Symptom:** `/health` returns `200`, but `/ready` returns `503` with `"connected": false`.

**Causes & Fixes:**
1. **RDS Still Provisioning or Rebooting:** RDS PostgreSQL takes 5–10 minutes on initial creation. Wait until RDS status is `available`.
2. **TLS Requirement Mismatch:** The RDS parameter group enforces `rds.force_ssl = "1"`. Ensure ECS task environment keeps `DB_SSLMODE=require`.
3. **Security Group Rule:** Confirm `rds-sg` permits TCP `5432` from `ecs-tasks-sg` (already wired by `terraform/modules/networking`).

## 5. GitHub Actions Fails on OIDC Login

**Symptom:** `Error: Not authorized to perform sts:AssumeRoleWithWebIdentity`.

**Causes & Fixes:**
1. **Repository Slug Mismatch:** Verify `var.github_repository` in Terraform matches exact casing (`FelixMathew/CloudDeploy-`). GitHub OIDC `sub` claims are case-sensitive (`owner/repo`).
2. **Branch or Environment Mismatch:** The IAM trust policy permits `repo:<owner>/<repo>:ref:refs/heads/main` and `repo:<owner>/<repo>:environment:*`. If deploying from a non-`main` branch without an environment, update `var.github_branch` or assign a GitHub Environment.
3. **Wrong Role ARN Variable:** Confirm GitHub Repository Variable `AWS_DEPLOY_ROLE_ARN` matches `terraform output -raw github_deploy_role_arn`.

## 6. ECR Push Fails with `ImageTagAlreadyExistsException`

**Symptom:** CI/CD fails pushing an image tag that already exists in ECR.

**Why:** ECR is intentionally configured with `image_tag_mutability = "IMMUTABLE"` so deployed image digests can never be silently overwritten.

**Fix:** Re-running a previous commit builds the same `sha-<7chars>` tag. Push a new commit (recommended) or include `${GITHUB_RUN_NUMBER}` in the tag if re-publishing identical commits is required.

## 7. `terraform destroy` Fails on ECR or Secrets Manager

**Symptom:** `RepositoryNotEmptyException` when destroying ECR, or `InvalidRequestException` recreating a Secret with the same name.

**Fixes:**
- **ECR:** For dev environments, use `ecr_force_delete = true`. For prod, manually delete unwanted images first to prevent accidental image loss.
- **Secrets Manager:** `aws_secretsmanager_secret` uses `name_prefix` so re-applies never collide with a pending-deletion secret. In dev, `secret_recovery_window_days = 0` deletes secrets immediately.

## 8. ECS Deployment Circuit Breaker Rolls Back Automatically

**Symptom:** `.github/workflows/deploy.yml` fails during `Deploy task definition to ECS Fargate & wait for stability`.

**How to Diagnose:**
1. Open **AWS Console → ECS → Clusters → `<cluster>` → Services → `<service>` → Deployments / Events** tab.
2. Check stopped task reasons (`Stopped reason`) and recent JSON error logs in CloudWatch Logs using:
   ```text
   fields @timestamp, level, message, error_type, request_id
   | filter level = "ERROR" or level = "WARNING"
   | sort @timestamp desc
   | limit 50
   ```
3. Verify the container boots cleanly locally via `docker run --rm -p 8000:8000 <image>` and responds `200` on `/health`.
