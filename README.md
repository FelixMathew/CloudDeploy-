# CloudDeploy – CI/CD Pipeline & Infrastructure-as-Code on AWS 2026

![AWS](https://img.shields.io/badge/AWS-ECS%20Fargate%20%7C%20ALB%20%7C%20RDS%20%7C%20ECR-FF9900?style=flat-square&logo=amazonaws&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-%3E%3D1.6.0-7B42BC?style=flat-square&logo=terraform&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Multi--Stage%20Non--Root-2496ED?style=flat-square&logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-OIDC%20CI%2FCD-2088FF?style=flat-square&logo=githubactions&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0%20%7C%20Python%203.11-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/Amazon%20RDS-PostgreSQL%2016-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

**CloudDeploy** is a production-minded AWS cloud platform and CI/CD reference implementation that packages a containerized **Python FastAPI** service, provisions a multi-AZ AWS architecture entirely through modular **Terraform**, and automates testing, security scanning, and zero-downtime **ECS Fargate** rollouts via **GitHub Actions** and **AWS OIDC**.

---

## Key Highlights

- **100% Modular Infrastructure as Code:** Provisioned a custom multi-AZ VPC, Application Load Balancer, ECS Fargate service, Amazon ECR repository, RDS PostgreSQL database, Secrets Manager, IAM OIDC roles, and CloudWatch observability through 7 composable Terraform modules.
- **Zero-Downtime Automated CI/CD:** Built GitHub Actions workflows that lint, typecheck, test, scan Docker images with Trivy, push immutable Git SHA images to ECR, and roll out zero-downtime ECS deployments with automatic circuit-breaker rollback on every merge to `main`.
- **Observability & Proactive Alerting:** Added a CloudWatch observability dashboard, JSON structured log metric filters, and 7 CloudWatch alarms covering ECS CPU/memory, ALB p95 latency, HTTP 5xx errors, unhealthy targets, and RDS CPU.
- **Defense-in-Depth Security:** Secured the stack with keyless GitHub Actions OIDC authentication, least-privilege IAM policies, private application and isolated database subnets, TLS-enforced RDS (`rds.force_ssl=1`), AWS Secrets Manager credential injection, and non-root container execution.

---

## Problem Statement & Objectives

Modern cloud engineering requires eliminating manual console clicks ("ClickOps"), hardcoded credentials, and risky manual deployments. CloudDeploy addresses these challenges with four core engineering goals:

1. **Reproducible Environments:** Define the entire network, compute, database, security, and monitoring stack declaratively in Terraform so environments can be created, audited, and destroyed consistently.
2. **Safe Continuous Delivery:** Gate every pull request with automated quality, unit/integration tests, container vulnerability scanning, and Terraform validation before allowing zero-downtime production rollouts.
3. **Zero Static Secrets:** Replace long-lived AWS IAM access keys and plaintext database passwords with short-lived GitHub OIDC tokens and Secrets Manager injection at ECS task startup.
4. **Operational Readiness:** Expose dedicated `/health` (liveness) and `/ready` (dependency readiness) probes, JSON logs with request correlation IDs, and CloudWatch alarms out of the box.

---

## System Architecture

```mermaid
flowchart TB
    Client["Client / API Consumer"] --> ALB["Application Load Balancer (Public Subnets)"]

    subgraph VPC["Custom Multi-AZ VPC (10.0.0.0/16)"]
        subgraph Public["Public Subnets (AZ-a, AZ-b)"]
            ALB
            NAT["NAT Gateway (single | per_az | none)"]
            IGW["Internet Gateway"]
        end

        subgraph PrivateApp["Private App Subnets (AZ-a, AZ-b)"]
            ECS["ECS Fargate Service (FastAPI Container :8000)"]
        end

        subgraph PrivateDB["Isolated DB Subnets (AZ-a, AZ-b)"]
            RDS["Amazon RDS PostgreSQL 16 (Encrypted, No Public IP)"]
        end

        ALB -->|"HTTP :8000 (ALB SG -> ECS SG)"| ECS
        ECS -->|"PostgreSQL :5432 TLS (ECS SG -> RDS SG)"| RDS
        ECS -->|"HTTPS :443 via NAT or VPC Endpoints"| NAT
        NAT --> IGW
    end

    ECR["Amazon ECR (Immutable Tags + Scan on Push)"] -.->|"Pull Image"| ECS
    SM["AWS Secrets Manager (RDS Credentials)"] -.->|"Runtime Env Injection"| ECS
    CW["CloudWatch Logs, Dashboard & Alarms"] <--|"JSON Logs & Metrics"| ECS
    CW <--|"Latency, 5XX, Healthy Hosts"| ALB
    CW <--|"CPU, Connections, Storage"| RDS
    SNS["Optional SNS Topic (Email Alerts)"] <--|"Alarm Trigger"| CW
```

### Request Flow (User → ALB → ECS Fargate → RDS)

1. A client sends an HTTPS request (or HTTP request redirected `301 -> 443` when an ACM certificate is attached) to the internet-facing **Application Load Balancer** in the public subnets.
2. The ALB terminates TLS (when configured), drops malformed headers (`drop_invalid_header_fields = true`), and forwards HTTP traffic on port `8000` to healthy **ECS Fargate** tasks running inside private subnets.
3. Each FastAPI container injects a correlation `X-Request-ID` header, validates payloads via Pydantic v2, and queries **Amazon RDS PostgreSQL** over TLS (`DB_SSLMODE=require`) inside the isolated DB subnet tier using credentials injected securely from **AWS Secrets Manager** at task launch.
4. Structured JSON logs ship to **CloudWatch Logs**, and ALB/ECS/RDS telemetry updates the **CloudWatch Dashboard** and triggers alarms if CPU, latency, or 5xx thresholds breach.

---

## CI/CD Pipeline Architecture

```mermaid
flowchart LR
    PR["Pull Request / Push to main"] --> CI["CI Workflow (.github/workflows/ci.yml)"]

    subgraph CIJobs["Continuous Integration Gates"]
        Lint["Ruff Lint & Format + Mypy + Secret Check"]
        Test["Pytest + Coverage Gate (>= 85%)"]
        TFVal["Terraform fmt -check & validate"]
        BuildScan["Docker Build + Smoke Test + Trivy CVE Scan"]
    end

    CI --> Lint --> Test --> BuildScan
    CI --> TFVal

    Merge["Merge to main"] --> CD["CD Workflow (.github/workflows/deploy.yml)"]
    subgraph CDJobs["Zero-Downtime ECS Rollout"]
        OIDC["AWS Auth via GitHub OIDC (No Static Keys)"]
        PushECR["Build sha-<commit>, Trivy Gate & Push to ECR"]
        DeployECS["Render Task Def & Update ECS Service"]
        Verify["Wait for Stability (Circuit Breaker) & Check /health + /ready"]
    end

    CD --> OIDC --> PushECR --> DeployECS --> Verify

    Manual["Manual Dispatch / TF PR"] --> Infra["Infra Workflow (.github/workflows/terraform.yml)"]
    Infra --> Plan["Terraform Plan Artifact"] --> Approve["Environment Reviewer Approval"] --> Apply["Terraform Apply"]
```

---

## Repository Directory Structure

```text
CloudDeploy-/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory, lifespan DB setup/teardown, middleware, error handlers
│   ├── config.py                # Pydantic Settings env config & safe SQLAlchemy URL construction
│   ├── database.py              # SQLAlchemy 2.0 engine, session dependency, SELECT 1 health probe
│   ├── logging_config.py        # CloudWatch-ready single-line JSON logging with X-Request-ID
│   ├── models.py                # SQLAlchemy ORM model (DeploymentRecord)
│   ├── schemas.py               # Pydantic v2 request/response schemas & validation
│   └── api/
│       ├── __init__.py
│       ├── health.py            # GET /, /health (liveness), /ready (readiness)
│       └── deployments.py       # CRUD API: /api/v1/deployments
├── tests/
│   ├── conftest.py              # Isolated SQLite test fixtures & TestClient with lifespan
│   ├── test_health.py           # Tests for /, /health, /ready (healthy & 503 degraded states)
│   ├── test_deployments.py      # CRUD, filtering, pagination, 404, and 422 validation tests
│   └── test_config.py           # Env URL encoding, fallback guardrails, JSON log format tests
├── terraform/
│   ├── modules/
│   │   ├── networking/          # Multi-AZ VPC, 3-tier subnets, IGW, NAT Gateway, optional VPC endpoints, SGs
│   │   ├── ecr/                 # Immutable ECR repo, scan-on-push, AES256/KMS encryption, lifecycle policy
│   │   ├── rds/                 # Encrypted RDS PostgreSQL 16, force SSL, random password, Secrets Manager
│   │   ├── iam/                 # ECS Execution & Task roles, GitHub OIDC provider & scoped deploy role
│   │   ├── alb/                 # Internet-facing ALB, TG (/health), HTTP->HTTPS redirect, TLS 1.3 listener
│   │   ├── ecs/                 # CloudWatch Log Group, ECS Cluster, Task Def, Service with circuit breaker
│   │   └── monitoring/          # CloudWatch Dashboard, log metric filter, 7 alarms, optional SNS email
│   ├── environments/
│   │   └── dev/                 # Cost-conscious dev Terraform root calling ../../modules/*
│   ├── main.tf                  # Root production-oriented Terraform orchestration
│   ├── locals.tf                # Naming conventions, image resolution, common tags
│   ├── variables.tf             # Validated input variables
│   ├── outputs.tf               # ALB URL, ECR repo, ECS names, OIDC role ARN, dashboard name
│   ├── providers.tf             # AWS provider with default_tags
│   ├── versions.tf              # Terraform >= 1.6.0, AWS ~> 5.70, Random ~> 3.6
│   ├── backend.tf.example       # Remote S3 + DynamoDB locking backend template
│   └── terraform.tfvars.example # Safe placeholder configuration template
├── .github/
│   ├── workflows/
│   │   ├── ci.yml               # Lint, typecheck, pytest, Terraform validate, Docker smoke test & Trivy
│   │   ├── deploy.yml           # OIDC ECR push & zero-downtime ECS Fargate deployment
│   │   └── terraform.yml        # PR plan & manual approval-gated Terraform apply
│   └── dependabot.yml           # Automated dependency updates for pip, Docker, Actions, Terraform
├── docs/
│   ├── architecture.md          # Network topology, subnet design, request lifecycle, ECS rollout details
│   ├── deployment.md            # Step-by-step local, Docker, Terraform, and OIDC deployment guide
│   ├── security.md              # IAM matrices, SG rules, secrets model, production checklist
│   └── troubleshooting.md       # Playbooks for ECS, ALB, RDS, OIDC, and Terraform failures
├── scripts/
│   └── validate_repo.py         # GitHub Actions YAML syntax & accidental secret/state checker
├── Dockerfile                   # Multi-stage python:3.11-slim-bookworm image running as UID 10001
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml           # Local FastAPI + PostgreSQL 16 integration stack
├── Makefile                     # Developer shortcuts (test, lint, typecheck, docker, tf-validate)
├── pyproject.toml               # Pytest, Ruff, and Mypy configuration
├── requirements.txt             # Pinned production Python dependencies
├── requirements-dev.txt         # Pinned test, lint, and typecheck dependencies
└── LICENSE                      # MIT License
```

---

## AWS Services & Responsibilities

| Service | Module | Responsibility |
| :--- | :--- | :--- |
| **Amazon VPC** | `modules/networking` | 3-tier subnet isolation (public, private app, isolated DB) across 2+ AZs with restrictive Security Groups and configurable NAT Gateway / VPC Endpoints. |
| **Amazon ECR** | `modules/ecr` | Stores versioned container images with `IMMUTABLE` tags, `scan_on_push`, encryption at rest, and automated cleanup lifecycle rules. |
| **Application Load Balancer** | `modules/alb` | Public HTTP/HTTPS entry point, TLS 1.3 termination, HTTP-to-HTTPS `301` redirection, header hardening, and `/health` target monitoring. |
| **Amazon ECS (Fargate)** | `modules/ecs` | Serverless container execution in private subnets with rolling `100%/200%` deployments, circuit-breaker rollback, and graceful SIGTERM shutdown. |
| **Amazon RDS (PostgreSQL 16)** | `modules/rds` | Encrypted managed PostgreSQL in isolated DB subnets with `rds.force_ssl=1`, automated backups, and zero public network exposure. |
| **AWS Secrets Manager** | `modules/rds` & `modules/ecs` | Securely stores auto-generated RDS credentials and injects them into ECS containers at boot without plaintext exposure. |
| **AWS IAM & OIDC** | `modules/iam` | Least-privilege ECS task/execution roles and keyless GitHub Actions OIDC federation scoped strictly to this repository and ECS service. |
| **Amazon CloudWatch & SNS** | `modules/monitoring` | Centralized JSON log retention, error log metric filters, 6-widget operational dashboard, 7 alarms, and optional email notifications via SNS. |

---

## Local Development & Application Endpoints

### FastAPI Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Service metadata (`service`, `version`, `environment`, `git_sha`, discovery links) |
| `GET` | `/health` | Container/ALB liveness probe returning `200 OK` with uptime |
| `GET` | `/ready` | Dependency readiness probe running `SELECT 1` against DB (`200` or `503`) |
| `GET` | `/api/v1/deployments` | List deployment audit records (supports `?environment=`, `?status=`, `?limit=`, `?offset=`) |
| `POST` | `/api/v1/deployments` | Create a new deployment record (`201 Created`) |
| `GET` | `/api/v1/deployments/{id}` | Fetch a single deployment record (`404` if missing) |
| `PATCH` | `/api/v1/deployments/{id}` | Update deployment status and notes |
| `DELETE` | `/api/v1/deployments/{id}` | Delete a deployment record (`204 No Content`) |

### Local Setup (Python)

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env

# Run quality gates & tests
ruff check app tests scripts
ruff format --check app tests scripts
mypy app tests
python scripts/validate_repo.py
pytest --cov=app --cov-report=term-missing

# Launch development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Docker Commands

```bash
# Build minimal multi-stage non-root image
docker build --build-arg GIT_SHA=local -t clouddeploy:local .

# Run standalone container (uses local SQLite fallback cleanly)
docker run --rm -p 8000:8000 --name clouddeploy-local clouddeploy:local

# Or run full FastAPI + PostgreSQL 16 stack via Docker Compose
docker compose up --build -d
curl -s http://localhost:8000/ready
docker compose down -v
```

---

## Terraform Provisioning

> **Important:** Infrastructure changes are managed separately from application CI/CD deploys. See [docs/deployment.md](docs/deployment.md) for the complete bootstrap sequence, including pushing the initial image to ECR before ECS starts tasks.

```bash
# Format check & validation (root and dev environments)
terraform fmt -check -recursive terraform
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate

# Provision dev environment
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply -target=module.ecr   # Step 1: create ECR & push initial v1.0.0 image
terraform plan -out=tfplan         # Step 2: review full infrastructure plan
terraform apply tfplan             # Step 3: provision VPC, ALB, RDS, IAM, ECS, Monitoring
```

### Cleanup (Avoid Ongoing AWS Charges)

```bash
cd terraform/environments/dev
terraform destroy
```

---

## GitHub Actions, AWS OIDC & Secrets Setup

### Required GitHub Repository Variables (**Settings → Secrets and variables → Actions → Variables**)

| Variable | Description |
| :--- | :--- |
| `AWS_REGION` | AWS region (e.g. `us-east-1`) |
| `AWS_DEPLOY_ROLE_ARN` | Terraform output `github_deploy_role_arn` |
| `ECR_REPOSITORY` | Terraform output `ecr_repository_name` |
| `ECS_CLUSTER` | Terraform output `ecs_cluster_name` |
| `ECS_SERVICE` | Terraform output `ecs_service_name` |
| `ECS_TASK_DEFINITION` | Terraform output `ecs_task_definition_family` |
| `ECS_CONTAINER_NAME` | `clouddeploy-api` |
| `APP_HEALTH_URL` | Optional ALB/custom domain URL for post-deploy `/health` and `/ready` checks |
| `AWS_TERRAFORM_ROLE_ARN` | Optional IAM role ARN for `.github/workflows/terraform.yml` |

### Why OIDC Instead of Static Keys?

The `iam` module creates an AWS IAM OIDC Identity Provider for `token.actions.githubusercontent.com` and an IAM role trusting only `repo:FelixMathew/CloudDeploy-:ref:refs/heads/main` (and GitHub Environments). GitHub Actions exchanges a short-lived signed JWT at runtime via `sts:AssumeRoleWithWebIdentity`, eliminating static `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secrets.

---

## Monitoring & Alerts

`terraform/modules/monitoring` provisions:
- **CloudWatch Log Group** (`/ecs/<name_prefix>`) with configurable retention (`14` days dev / `30` days prod).
- **Log Metric Filter** tracking `"level": "ERROR"` in structured JSON application logs.
- **CloudWatch Dashboard** (`<name_prefix>-observability`) visualizing ECS CPU/memory, ALB requests/status codes, ALB average & p95 latency, healthy/unhealthy hosts, and RDS CPU/connections/storage.
- **7 CloudWatch Alarms** (`ecs-high-cpu`, `ecs-high-memory`, `alb-high-latency`, `alb-target-5xx`, `alb-elb-5xx`, `alb-unhealthy-hosts`, `rds-high-cpu`) with optional **SNS email notifications** (`alarm_email`).

---

## Security & Cost Considerations

- **Security:** Deep dive and production-hardening checklist available in [docs/security.md](docs/security.md).
- **Troubleshooting:** Step-by-step diagnostic playbooks in [docs/troubleshooting.md](docs/troubleshooting.md).
- **Estimated AWS Cost (Dev Environment):** Running continuously in `us-east-1` with `nat_gateway_mode = "single"`, 1× Fargate task (`0.25 vCPU / 512 MiB`), 1× ALB, and 1× `db.t4g.micro` costs roughly **\$65–\$80/month** (driven primarily by the NAT Gateway at ~\$32/mo and ALB at ~\$16/mo).
  - **Cost-Saving Tip:** Set `nat_gateway_mode = "none"` and `enable_vpc_endpoints = true` (or destroy the stack with `terraform destroy` when not actively demonstrating it) to eliminate NAT Gateway hourly costs.

---

## Limitations & Future Improvements

- **Database Schema Migrations:** The application currently initializes schema via SQLAlchemy `create_all()` on startup for simplicity; production multi-revision schemas should integrate **Alembic** migrations as an ECS one-off pre-deploy task.
- **Autoscaling:** Add `aws_appautoscaling_target` and target-tracking policies for ECS Fargate task count based on CPU and ALB `RequestCountPerTarget`.
- **Edge Security & Multi-Region:** Add AWS WAFv2 WebACL rules on the ALB and blue/green CodeDeploy traffic shifting for canary releases.

---

## License

This project is licensed under the [MIT License](LICENSE).
