# CloudDeploy Deployment Guide

This guide walks through local development, Docker verification, Terraform provisioning, AWS OIDC setup, GitHub Actions CI/CD configuration, and resource cleanup.

## 1. Prerequisites

| Tool / Account | Minimum Version | Purpose |
| :--- | :--- | :--- |
| Python | 3.11+ | Running FastAPI locally and executing `pytest`, `ruff`, `mypy` |
| Docker | 24.0+ | Building and testing container images locally |
| Terraform | 1.6.0+ | Provisioning AWS infrastructure |
| AWS CLI | v2 | Bootstrapping initial ECR image push and inspecting resources |
| AWS Account + IAM Permissions | Admin / PowerUser for initial bootstrap | Creating VPC, ECR, ECS, ALB, RDS, IAM, CloudWatch |
| GitHub Repository | `FelixMathew/CloudDeploy-` | Hosting code and executing GitHub Actions workflows |

## 2. Local Development & Testing

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

# 2. Install runtime and development dependencies
pip install -r requirements-dev.txt

# 3. Copy environment template (uses local SQLite fallback automatically)
cp .env.example .env

# 4. Run quality gates
ruff check app tests scripts
ruff format --check app tests scripts
mypy app tests
pytest --cov=app --cov-report=term-missing

# 5. Start the API locally
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify locally:
- `http://localhost:8000/` — Service metadata
- `http://localhost:8000/health` — Liveness probe
- `http://localhost:8000/ready` — Readiness probe (checks database connectivity)
- `http://localhost:8000/docs` — Interactive OpenAPI Swagger UI

## 3. Local Docker & PostgreSQL Testing

Build and run the standalone container (uses non-root `appuser` UID `10001` and local SQLite fallback):

```bash
docker build --build-arg GIT_SHA=local -t clouddeploy:local .
docker run --rm -p 8000:8000 --name clouddeploy-local clouddeploy:local
```

Test the full FastAPI + PostgreSQL 16 integration locally with Docker Compose:

```bash
docker compose up --build -d
curl -s http://localhost:8000/ready
docker compose down -v
```

## 4. Provisioning AWS Infrastructure with Terraform

### Step 4.1: Configure Remote State (Recommended for Teams & CI/CD)

Create an encrypted S3 bucket and DynamoDB lock table once in your AWS account, then copy `terraform/backend.tf.example` to `terraform/backend.tf` (or `terraform/environments/dev/backend.tf`) and fill in your bucket name and table.

### Step 4.2: Prepare `terraform.tfvars`

Choose either the root production-oriented stack (`terraform/`) or the dev-tuned stack (`terraform/environments/dev/`):

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` (never commit this file — `.gitignore` excludes `*.tfvars`).

### Step 4.3: Bootstrap ECR Before Starting ECS Tasks

Because the `ecs` module launches Fargate tasks pulling from your private ECR repository (`image_tag = "v1.0.0"`), the initial container image must exist in ECR before ECS tasks can reach steady state.

```bash
# 1. Initialize and validate
terraform init
terraform fmt -check -recursive ../..
terraform validate

# 2. Provision the ECR repository first
terraform apply -target=module.ecr

# 3. Authenticate Docker to ECR and push the initial v1.0.0 image
AWS_REGION="us-east-1"
ECR_URL=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_URL"

docker build --build-arg GIT_SHA=v1.0.0 -t "${ECR_URL}:v1.0.0" ../../..
docker push "${ECR_URL}:v1.0.0"

# 4. Provision the complete AWS stack
terraform plan -out=tfplan
terraform apply tfplan
```

Capture the Terraform outputs needed for GitHub Actions:

```bash
terraform output
```

### Step 4.4: Optional HTTPS / ACM & Custom Domain Setup

By default, when `acm_certificate_arn = null`, the ALB listens on HTTP port `80` and forwards traffic directly to ECS. To enable HTTPS:

1. Register or host a domain in **Route 53** (or external DNS).
2. Request a public TLS certificate in **AWS Certificate Manager (ACM)** in the **same AWS region** as the ALB (`var.aws_region`) and complete DNS validation.
3. Set `acm_certificate_arn = "arn:aws:acm:<region>:<account>:certificate/<id>"` in `terraform.tfvars` and run `terraform apply`.
4. Create an Alias `A` record in Route 53 pointing your domain (e.g. `api.example.com`) to `module.alb.alb_dns_name`.
5. Port `80` automatically switches to an `HTTP 301` permanent redirect to HTTPS port `443` using `ELBSecurityPolicy-TLS13-1-2-2021-06`.

## 5. Configuring GitHub Actions CI/CD & OIDC

### Step 5.1: AWS OIDC Identity Provider

`terraform/modules/iam` automatically creates the `token.actions.githubusercontent.com` OIDC provider and `github_deploy_role` when `create_github_oidc_provider = true`. If your AWS account already has an OIDC provider for GitHub Actions, set:

```hcl
create_github_oidc_provider       = false
existing_github_oidc_provider_arn = "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
```

### Step 5.2: GitHub Repository Variables & Environments

In GitHub, navigate to **Settings → Secrets and variables → Actions → Variables** and add:

| Variable Name | Example Value | Source / Notes |
| :--- | :--- | :--- |
| `AWS_REGION` | `us-east-1` | Target AWS region |
| `AWS_DEPLOY_ROLE_ARN` | `arn:aws:iam::123456789012:role/clouddeploy-dev-github-deploy-role` | Output `github_deploy_role_arn` from Terraform |
| `ECR_REPOSITORY` | `clouddeploy-dev-api` | Output `ecr_repository_name` from Terraform |
| `ECS_CLUSTER` | `clouddeploy-dev-cluster` | Output `ecs_cluster_name` from Terraform |
| `ECS_SERVICE` | `clouddeploy-dev-service` | Output `ecs_service_name` from Terraform |
| `ECS_TASK_DEFINITION` | `clouddeploy-dev-app` | Output `ecs_task_definition_family` from Terraform |
| `ECS_CONTAINER_NAME` | `clouddeploy-api` | Container name inside task definition |
| `DEPLOY_ENVIRONMENT` | `production` | GitHub Environment name used by `deploy.yml` |
| `APP_HEALTH_URL` | `http://<alb-dns-name>` or `https://api.example.com` | Optional; enables post-deploy `/health` + `/ready` smoke checks |
| `AWS_TERRAFORM_ROLE_ARN` | `arn:aws:iam::123456789012:role/clouddeploy-terraform-ci-role` | Optional; used by `.github/workflows/terraform.yml` |

No AWS access keys (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`) are stored in GitHub Secrets.

### Step 5.3: GitHub Environments Approval Gate

Create the following GitHub Environments under **Settings → Environments**:
- `production` — Target environment for `.github/workflows/deploy.yml` (optionally configure branch rule `main`).
- `dev-infra` and `production-infra` — Used by `.github/workflows/terraform.yml` for `workflow_dispatch` applies. Add **Required reviewers** on these environments so `terraform apply` pauses for explicit human approval after `plan` finishes.

## 6. Post-Deployment Verification

```bash
APP_URL=$(terraform output -raw application_url)
curl -fsS "${APP_URL}/health"
curl -fsS "${APP_URL}/ready"

# Test the sample business API against RDS PostgreSQL
curl -s -X POST "${APP_URL}/api/v1/deployments" \
  -H "Content-Type: application/json" \
  -d '{"service_name":"clouddeploy-api","environment":"production","version":"v1.0.0","image_tag":"sha-initial"}'

curl -s "${APP_URL}/api/v1/deployments"
```

## 7. Cleanup & Avoiding Ongoing AWS Charges

When tearing down a demo or dev environment:

1. In `terraform/environments/dev`, `ecr_force_delete = true`, `rds_skip_final_snapshot = true`, and `secret_recovery_window_days = 0` allow clean deletion without orphaned images or snapshots.
2. In the root production stack (`terraform/`), disable deletion protection (`alb_deletion_protection = false`, `rds_deletion_protection = false`) if enabled, empty or enable `ecr_force_delete = true`, and run:

```bash
terraform destroy
```

3. Verify in the AWS Console that NAT Gateways, Application Load Balancers, RDS instances, and Elastic IPs have been terminated.
