# CloudDeploy Architecture Guide

This document details the AWS network topology, compute orchestration, database security model, observability design, and Terraform module boundaries of **CloudDeploy**.

## 1. High-Level AWS Topology

```mermaid
flowchart TB
    User["Client / API Consumer"] --> DNS["Route 53 / Custom Domain (Optional)"]
    DNS --> ALB["Application Load Balancer (Public Subnets)"]

    subgraph VPC["Custom VPC (10.0.0.0/16 across 2 AZs)"]
        subgraph Pub["Public Subnets (AZ-a / AZ-b)"]
            ALB
            NAT["NAT Gateway (single or per_az)"]
            IGW["Internet Gateway"]
        end

        subgraph PrivApp["Private App Subnets (AZ-a / AZ-b)"]
            ECS["ECS Fargate Service (clouddeploy-api, Port 8000)"]
        end

        subgraph PrivDB["Isolated DB Subnets (AZ-a / AZ-b)"]
            RDS["Amazon RDS PostgreSQL 16 (Encrypted, TLS Enforced)"]
        end

        ALB -->|"TCP 8000 (ALB SG -> ECS SG)"| ECS
        ECS -->|"TCP 5432 + SSL (ECS SG -> RDS SG)"| RDS
        ECS -->|"HTTPS 443 via NAT or VPC Endpoints"| AWSAPI["ECR / CloudWatch Logs / Secrets Manager"]
        NAT --> IGW
    end

    SM["AWS Secrets Manager (RDS Credentials JSON)"] -.->|"Injected at container boot"| ECS
    ECR["Amazon ECR (Immutable SHA Tags)"] -.->|"Image pull"| ECS
    CW["CloudWatch Logs, Dashboard & Alarms"] <--|"Structured JSON logs & metrics"| ECS
    CW <--|"ALB & RDS telemetry"| ALB
    CW <--|"RDS metrics"| RDS
```

## 2. Three-Tier Subnet Design

Every environment provisions subnets evenly across `az_count` Availability Zones (default `2`) using `cidrsubnet()`:

| Tier | Route Table | Outbound Internet | Hosted Resources | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Public** | `aws_route_table.public` | Direct via Internet Gateway | Application Load Balancer, NAT Gateway | Edge ingress and egress translation; `map_public_ip_on_launch = false`. |
| **Private App** | `aws_route_table.private_app` | Via NAT Gateway (`single` or `per_az`) or VPC Endpoints | ECS Fargate Tasks | Isolates application containers from direct internet ingress. |
| **Private DB** | `aws_route_table.private_db` | None (no IGW or NAT route) | RDS PostgreSQL DB Subnet Group | Completely isolates database network interfaces inside the VPC. |

### NAT Gateway Cost vs. Resilience Options

`terraform/modules/networking` supports three `nat_gateway_mode` values:

- **`single` (Default):** Provisions 1 NAT Gateway in AZ 1 shared by all private app subnets (~$32/month + data processing). Best balance for staging and portfolio demos.
- **`per_az`:** Provisions 1 NAT Gateway per Availability Zone for full AZ-fault isolation. Recommended for production workloads.
- **`none`:** Omits NAT Gateways entirely (~$0 NAT hourly cost). Pair with `enable_vpc_endpoints = true` to provision S3 Gateway (free) and Interface PrivateLink endpoints (`ecr.api`, `ecr.dkr`, `logs`, `secretsmanager`) so private Fargate tasks can pull images, fetch secrets, and ship logs without traversing the public internet.

## 3. Request Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant Client
    participant ALB as Application Load Balancer
    participant ECS as FastAPI on ECS Fargate
    participant SM as AWS Secrets Manager
    participant RDS as RDS PostgreSQL

    Note over ECS,SM: Task Startup Phase
    SM-->>ECS: Inject DB_HOST, DB_PORT, DB_NAME, DB_USERNAME, DB_PASSWORD
    ECS->>RDS: Initialize SQLAlchemy connection pool (sslmode=require)

    Note over Client,RDS: Runtime API Request
    Client->>ALB: HTTPS 443 (or HTTP 80 -> 301 HTTPS)
    ALB->>ECS: HTTP 8000 (attaches X-Forwarded-For / X-Request-ID)
    ECS->>RDS: Parameterized SQL query over TLS
    RDS-->>ECS: Result rows
    ECS-->>ALB: JSON response + X-Request-ID + X-Process-Time-Ms
    ALB-->>Client: HTTP response
```

## 4. Zero-Downtime ECS Fargate Deployment Mechanics

The ECS service (`terraform/modules/ecs/main.tf`) uses four safeguards working together:

1. **Rolling Surge Window:** `deployment_minimum_healthy_percent = 100` and `deployment_maximum_percent = 200` launch new Fargate tasks and wait for ALB `/health` target health checks to pass (`healthy_threshold = 2`) before draining old tasks.
2. **Graceful Connection Draining:** ALB target group `deregistration_delay = 30` and ECS `stopTimeout = 30` pair with Uvicorn's `--timeout-graceful-shutdown 30` and FastAPI's `lifespan` shutdown hook (`dispose_db()`) so in-flight HTTP requests complete before the container exits.
3. **Deployment Circuit Breaker:** `deployment_circuit_breaker { enable = true, rollback = true }` automatically detects failing task startups or repeated `/health` failures and rolls the service back to the last stable revision.
4. **Terraform / CI Separation:** `lifecycle { ignore_changes = [task_definition] }` prevents subsequent `terraform plan` runs from reverting immutable `sha-<commit>` task definitions deployed by GitHub Actions.

## 5. Terraform Module Architecture

```mermaid
flowchart LR
    Root["terraform/main.tf or environments/dev/main.tf"] --> Net["modules/networking"]
    Root --> ECR["modules/ecr"]
    Root --> RDS["modules/rds"]
    Root --> ALB["modules/alb"]
    Root --> IAM["modules/iam"]
    Root --> ECS["modules/ecs"]
    Root --> Mon["modules/monitoring"]

    Net --> RDS
    Net --> ALB
    Net --> ECS
    ECR --> IAM
    ECR --> ECS
    RDS --> IAM
    RDS --> ECS
    ALB --> ECS
    IAM --> ECS
    ECS --> Mon
    ALB --> Mon
    RDS --> Mon
```
