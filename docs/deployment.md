# Deployment Guide

This guide covers local development, Docker verification, Terraform provisioning, GitHub OIDC setup, and resource cleanup.

## 1. Prerequisites

- Python 3.11+
- Docker (for container builds and Compose testing)
- Terraform `>= 1.6.0` and AWS CLI v2 (for AWS provisioning)
- An AWS account and fork/mirror permissions on the target GitHub repository

## 2. Local Development

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env

ruff check app tests scripts
ruff format --check app tests scripts
mypy app tests
python scripts/validate_repo.py
pytest --cov=app --cov-report=term-missing

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Local SQLite (`./data/clouddeploy.db`) is used automatically when `DB_HOST` and `DATABASE_URL` are unset.

## 3. Local Docker and PostgreSQL Testing

```bash
# Single container (SQLite fallback)
docker build --build-arg GIT_SHA=local -t clouddeploy:local .
docker run --rm -p 8000:8000 --name clouddeploy-local clouddeploy:local

# Full API + PostgreSQL 16 integration
docker compose up --build -d
curl -s http://localhost:8000/ready
docker compose down -v
```

## 4. Terraform Provisioning

### Remote State Setup (Recommended)

Before sharing state or running `.github/workflows/terraform.yml`:
1. Create an S3 bucket with versioning, default SSE-S3/KMS encryption, and public access blocked.
2. Create a DynamoDB table with partition key `LockID` (`String`).
3. Copy `terraform/backend.tf.example` to `terraform/backend.tf` (or use `terraform/environments/dev/backend.hcl.example` with `-backend-config`).

### Initial AWS Provisioning (ECR Bootstrap)

Because the ECS task definition references `${ecr_repository_url}:${var.image_tag}` (`v1.0.0`), create the ECR repository and push an initial image before starting ECS tasks:

```bash
cd terraform
cp environments/dev/terraform.tfvars.example environments/dev/dev.tfvars

terraform init
terraform validate

# 1. Create ECR repository
terraform apply -var-file=environments/dev/dev.tfvars -target=module.ecr

# 2. Build and push bootstrap image
ECR_URL=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin "$ECR_URL"
docker build --build-arg GIT_SHA=v1.0.0 -t "${ECR_URL}:v1.0.0" ..
docker push "${ECR_URL}:v1.0.0"

# 3. Provision remaining infrastructure
terraform plan -var-file=environments/dev/dev.tfvars -out=tfplan
terraform apply tfplan
```

Note the outputs (`alb_dns_name`, `ecr_repository_name`, `ecs_cluster_name`, `ecs_service_name`, `ecs_task_definition_family`, `github_deploy_role_arn`).

### Enabling HTTPS (Optional)

By default (`acm_certificate_arn = null`), the ALB accepts HTTP on port `80`. To enable HTTPS:
1. Request and DNS-validate a public ACM certificate in the same AWS region as the ALB.
2. Set `acm_certificate_arn` in your `.tfvars` file and run `terraform apply`.
3. Point a Route 53 Alias `A` record to `alb_dns_name`.
4. Port `80` switches to an `HTTP 301` redirect to port `443` (`ELBSecurityPolicy-TLS13-1-2-2021-06`).

## 5. GitHub Actions and OIDC Setup

1. If your AWS account already has an IAM OIDC provider for `token.actions.githubusercontent.com`, set:
   ```hcl
   create_github_oidc_provider       = false
   existing_github_oidc_provider_arn = "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
   ```
2. Add GitHub Repository Variables under **Settings -> Secrets and variables -> Actions -> Variables**:
   - `AWS_REGION`
   - `AWS_DEPLOY_ROLE_ARN`
   - `ECR_REPOSITORY`
   - `ECS_CLUSTER`
   - `ECS_SERVICE`
   - `ECS_TASK_DEFINITION`
   - `ECS_CONTAINER_NAME` (`clouddeploy-api`)
   - `APP_HEALTH_URL` (optional; enables post-deploy `/health` and `/ready` curl checks)
   - `AWS_TERRAFORM_ROLE_ARN` (optional; required only if running `.github/workflows/terraform.yml` against AWS)
3. Under **Settings -> Environments**, create `production`, `dev-infra`, and `production-infra`, and configure required reviewers on `dev-infra` and `production-infra` so `terraform apply` requires manual approval.

## 6. Post-Deploy Verification and Cleanup

```bash
APP_URL=$(terraform -chdir=terraform output -raw application_url)
curl -fsS "${APP_URL}/health"
curl -fsS "${APP_URL}/ready"
curl -s -X POST "${APP_URL}/api/v1/deployments" \
  -H "Content-Type: application/json" \
  -d '{"service_name":"clouddeploy-api","environment":"dev","version":"v1.0.0","image_tag":"v1.0.0"}'
```

To destroy all resources:

```bash
cd terraform
terraform destroy -var-file=environments/dev/dev.tfvars
```

If destroying a stack where `ecr_force_delete = false` or `rds_deletion_protection = true`, empty ECR / disable deletion protection first.
