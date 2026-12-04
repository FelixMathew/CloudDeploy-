# CloudDeploy

CloudDeploy is an AWS container deployment stack and CI/CD reference repository. It pairs a Python FastAPI service (`app/`) with modular Terraform infrastructure (`terraform/`) and GitHub Actions workflows (`.github/workflows/`) to build container images, scan them, store them in Amazon ECR, and roll out updates to Amazon ECS Fargate backed by Amazon RDS PostgreSQL.

## Architecture and Request Flow

```mermaid
flowchart TB
    Client["Client"] --> ALB["Application Load Balancer (Public Subnets)"]

    subgraph VPC["VPC (Multi-AZ)"]
        subgraph Public["Public Subnets"]
            ALB
            NAT["NAT Gateway"]
            IGW["Internet Gateway"]
        end

        subgraph PrivateApp["Private App Subnets"]
            ECS["ECS Fargate Tasks (FastAPI :8000)"]
        end

        subgraph PrivateDB["Isolated DB Subnets"]
            RDS["RDS PostgreSQL 16 (No Public IP)"]
        end

        ALB -->|"HTTP :8000 (ALB SG -> ECS SG)"| ECS
        ECS -->|"PostgreSQL :5432 TLS (ECS SG -> RDS SG)"| RDS
        ECS -->|"HTTPS :443 via NAT or VPC Endpoints"| NAT
        NAT --> IGW
    end

    ECR["Amazon ECR (Immutable SHA Tags)"] -.->|"Image pull"| ECS
    SM["AWS Secrets Manager"] -.->|"DB_* injection at startup"| ECS
    CW["CloudWatch Logs, Dashboard & Alarms"] <--|"JSON logs & metrics"| ECS
    CW <--|"ALB metrics"| ALB
    CW <--|"RDS metrics"| RDS
```

**Runtime request path:**
1. Incoming HTTP/HTTPS traffic arrives at the internet-facing ALB in the public subnets. When `acm_certificate_arn` is set, port `80` issues a `301` redirect to HTTPS `443`; otherwise port `80` forwards directly to the target group.
2. The ALB forwards requests on port `8000` to ECS Fargate tasks running in private subnets.
3. Each FastAPI worker attaches an `X-Request-ID` header, writes single-line JSON logs to stdout (collected by `awslogs`), and queries RDS PostgreSQL in the isolated DB subnets over TLS (`DB_SSLMODE=require`).
4. Database host, port, name, username, and password are injected at task startup from AWS Secrets Manager by the ECS agent.
5. For local runs without PostgreSQL, `app/config.py` falls back to SQLite (`./data/clouddeploy.db`) unless `ALLOW_SQLITE_FALLBACK=false`.

## Why Each AWS Service Is Used

| Service | Module | Role in Stack |
| :--- | :--- | :--- |
| **VPC, Subnets, NAT, SGs** | `terraform/modules/networking` | Isolates ALB (public), ECS tasks (private), and RDS (isolated private with no internet route). |
| **Amazon ECR** | `terraform/modules/ecr` | Stores container images with `IMMUTABLE` tags, scan-on-push, and lifecycle cleanup. |
| **Application Load Balancer** | `terraform/modules/alb` | Public entry point, optional TLS 1.3 termination, invalid-header filtering, and `/health` target checks. |
| **ECS Fargate** | `terraform/modules/ecs` | Runs serverless containers without managing EC2 nodes; uses `100%/200%` rolling updates and deployment circuit breaker rollback. |
| **RDS PostgreSQL 16** | `terraform/modules/rds` | Managed encrypted relational database with `rds.force_ssl=1` and automated backups. |
| **Secrets Manager** | `terraform/modules/rds` & `ecs` | Stores the Terraform-generated database password and exposes JSON keys to ECS without plaintext env vars. |
| **IAM & GitHub OIDC** | `terraform/modules/iam` | Separates ECS execution vs runtime task roles and issues short-lived OIDC credentials to GitHub Actions. |
| **CloudWatch & SNS** | `terraform/modules/monitoring` | Retains container logs, tracks `ERROR`/`CRITICAL` log entries, builds an observability dashboard, and defines 7 alarms with optional SNS email alerts. |

## Repository Structure

```text
CloudDeploy-/
├── app/
│   ├── api/
│   │   ├── deployments.py        # CRUD routes under /api/v1/deployments
│   │   └── health.py             # /, /health (liveness), /ready (DB readiness)
│   ├── config.py                 # Pydantic BaseSettings & SQLAlchemy URL builder
│   ├── database.py               # Engine lifecycle, get_db session, SELECT 1 probe
│   ├── logging_config.py         # Single-line JSON logger with request_id context
│   ├── main.py                   # App factory, lifespan hooks, middleware, error handlers
│   ├── models.py                 # SQLAlchemy DeploymentRecord model
│   └── schemas.py                # Request/response Pydantic schemas
├── tests/
│   ├── conftest.py               # Isolated temporary SQLite test client fixture
│   ├── test_config.py            # URL encoding, validation, and JSON logging tests
│   ├── test_deployments.py       # CRUD, filtering, pagination, 404/422 tests
│   └── test_health.py            # /, /health, and /ready (200 and 503) tests
├── terraform/
│   ├── environments/dev/
│   │   ├── backend.hcl.example   # Partial S3 backend config for dev state
│   │   └── terraform.tfvars.example
│   ├── modules/                  # networking, ecr, rds, iam, alb, ecs, monitoring
│   ├── backend.tf.example        # S3 + DynamoDB state locking template
│   ├── locals.tf
│   ├── main.tf
│   ├── outputs.tf
│   ├── providers.tf
│   ├── terraform.tfvars.example
│   ├── variables.tf
│   └── versions.tf
├── .github/workflows/
│   ├── ci.yml                    # Lint, typecheck, pytest, TF validate, Docker smoke + Trivy
│   ├── deploy.yml                # Test gate, OIDC ECR push, ECS rolling deploy
│   └── terraform.yml             # PR plan and approval-gated apply
├── docs/                         # Detailed architecture, deployment, security, troubleshooting
├── scripts/validate_repo.py      # YAML syntax and secret/state file check
├── Dockerfile                    # Non-root python:3.11-slim-bookworm image
├── docker-compose.yml            # Local FastAPI + PostgreSQL 16 stack
├── Makefile
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Local Development and Testing

Requires Python 3.11+.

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

Endpoints once running:
- `GET /` — service name, version, environment, `git_sha`
- `GET /health` — liveness check (`200 OK`)
- `GET /ready` — executes `SELECT 1` against the configured database (`200` or `503`)
- `GET /docs` — Swagger UI
- `/api/v1/deployments` — `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`

## Docker Build and Run

```bash
# Build and run standalone (uses local SQLite fallback)
docker build --build-arg GIT_SHA=local -t clouddeploy:local .
docker run --rm -p 8000:8000 --name clouddeploy-local clouddeploy:local

# Or test against PostgreSQL 16 via Compose
docker compose up --build -d
curl -s http://localhost:8000/ready
docker compose down -v
```

## Terraform Deployment and Cleanup

Requires Terraform `>= 1.6.0` and AWS CLI v2 configured for your account.

Because the ECS task definition references `${ecr_repository_url}:${var.image_tag}` (`v1.0.0` by default), push an initial image to ECR before letting ECS bring up the service:

```bash
cd terraform
cp environments/dev/terraform.tfvars.example environments/dev/dev.tfvars

terraform fmt -check -recursive .
terraform init
terraform validate

# 1. Provision ECR first and push the bootstrap image
terraform apply -var-file=environments/dev/dev.tfvars -target=module.ecr
ECR_URL=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin "$ECR_URL"
docker build --build-arg GIT_SHA=v1.0.0 -t "${ECR_URL}:v1.0.0" ..
docker push "${ECR_URL}:v1.0.0"

# 2. Provision the rest of the stack
terraform plan -var-file=environments/dev/dev.tfvars -out=tfplan
terraform apply tfplan
```

See [docs/deployment.md](docs/deployment.md) for remote S3/DynamoDB backend setup (`backend.tf.example`) and optional ACM HTTPS configuration.

To tear down the dev environment and stop billing:

```bash
cd terraform
terraform destroy -var-file=environments/dev/dev.tfvars
```

## GitHub OIDC and CI/CD Configuration

```mermaid
flowchart LR
    PR["Pull Request / Push to main"] --> CI["ci.yml: Ruff, Mypy, Pytest, TF Validate, Docker Smoke, Trivy"]
    Merge["Push to main"] --> TestGate["deploy.yml (test): Pytest"] --> OIDC["deploy.yml (deploy): AWS OIDC -> ECR sha-<commit> -> ECS Rollout"]
    Manual["TF PR / Manual Dispatch"] --> TFPlan["terraform.yml (plan)"] --> EnvGate["GitHub Environment Approval"] --> TFApply["terraform.yml (apply)"]
```

- **`.github/workflows/ci.yml`** runs on pull requests and pushes to `main`.
- **`.github/workflows/deploy.yml`** runs tests first, authenticates with AWS using `aws-actions/configure-aws-credentials` via OIDC (`id-token: write` scoped to the `deploy` job only), builds and scans `sha-<7chars>`, pushes to ECR, downloads the live task definition, updates the image, waits for ECS service stability, and optionally verifies `APP_HEALTH_URL/health` and `/ready`.
- **`.github/workflows/terraform.yml`** keeps infrastructure changes separate from app merges. PRs run `fmt`, `validate`, and `plan`; `apply` runs only via manual `workflow_dispatch` gated behind GitHub Environments (`dev-infra` / `production-infra`).

Required GitHub Repository Variables (**Settings -> Secrets and variables -> Actions -> Variables**):

| Variable | Value Source |
| :--- | :--- |
| `AWS_REGION` | Target AWS region (e.g. `us-east-1`) |
| `AWS_DEPLOY_ROLE_ARN` | Terraform output `github_deploy_role_arn` |
| `ECR_REPOSITORY` | Terraform output `ecr_repository_name` |
| `ECS_CLUSTER` | Terraform output `ecs_cluster_name` |
| `ECS_SERVICE` | Terraform output `ecs_service_name` |
| `ECS_TASK_DEFINITION` | Terraform output `ecs_task_definition_family` |
| `ECS_CONTAINER_NAME` | `clouddeploy-api` |
| `APP_HEALTH_URL` | Optional ALB or custom HTTPS URL for post-deploy checks |
| `AWS_TERRAFORM_ROLE_ARN` | Optional OIDC role ARN for `.github/workflows/terraform.yml` |

Note: Third-party actions in `.github/workflows/` are pinned to commit SHAs.

## Monitoring and Troubleshooting

`terraform/modules/monitoring` creates:
- CloudWatch Log Group `/ecs/<project>-<env>` with configurable retention (`14` days dev, `30` days prod).
- Metric filter counting `"level": "ERROR"` and `"CRITICAL"` JSON log records.
- Dashboard `<project>-<env>-observability` covering ECS CPU/memory, ALB requests/status codes, ALB average and p95 latency, healthy/unhealthy host counts, and RDS CPU/connections/free storage.
- 7 alarms (`ecs-high-cpu`, `ecs-high-memory`, `alb-high-latency`, `alb-target-5xx`, `alb-elb-5xx`, `alb-unhealthy-hosts`, `rds-high-cpu`), wired to an SNS email topic when `alarm_email` is set.

Common failure runbooks (ECR pull errors, Secrets Manager initialization errors, `/ready` returning `503`, OIDC failures, and ECS rollbacks) are documented in [docs/troubleshooting.md](docs/troubleshooting.md).

## Security and AWS Cost Warnings

- **Security:** Private subnets for ECS and RDS, zero static AWS keys in GitHub, RDS TLS enforcement (`rds.force_ssl=1`), non-root container (`appuser` UID `10001`), immutable ECR tags, and Trivy scanning on `CRITICAL,HIGH` CVEs. Note that without `acm_certificate_arn`, the ALB serves plain HTTP on port `80`—set `acm_certificate_arn` before handling non-test traffic. Full details and hardening checklist are in [docs/security.md](docs/security.md).
- **AWS Cost Warning:** This stack is **not** free-tier free if left running continuously. In `us-east-1`, `nat_gateway_mode = "single"` (~$32/month), ALB (~$16/month), `db.t4g.micro` (~$12–$15/month), and Fargate tasks (~$9/task/month) add up to roughly **$70–$85/month**. To avoid NAT Gateway hourly charges during experimentation, set `nat_gateway_mode = "none"` and `enable_vpc_endpoints = true` (though PrivateLink interface endpoints also carry hourly charges, ~$7.30/endpoint/month), or run `terraform destroy` right after testing.

## Known Limitations and Future Improvements

- **Verification Scope:** Python unit/integration tests, Ruff, Mypy, YAML/secret checks, and a local Uvicorn smoke test were run locally; Docker builds, Trivy scans, `terraform validate`, and AWS provisioning require Docker, Terraform, and AWS credentials (automated in `.github/workflows/`).
- **Schema Migrations:** Tables are created on startup via `Base.metadata.create_all()`. For multi-version production schemas, introduce Alembic migrations as a pre-deploy ECS run-task step.
- **Autoscaling & Edge WAF:** Add ECS Service Application Auto Scaling policies and attach an AWS WAFv2 WebACL to the ALB.

## License

[MIT](LICENSE)
