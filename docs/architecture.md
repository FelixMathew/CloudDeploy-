# Architecture Notes

This document explains how the network, compute, database, and Terraform module boundaries fit together in CloudDeploy.

## Network Topology

```mermaid
flowchart TB
    Client["Client"] --> ALB["Application Load Balancer (Public Subnets)"]

    subgraph VPC["VPC (10.0.0.0/16 across 2 AZs)"]
        subgraph Pub["Public Subnets"]
            ALB
            NAT["NAT Gateway (single or per_az)"]
            IGW["Internet Gateway"]
        end

        subgraph PrivApp["Private App Subnets"]
            ECS["ECS Fargate Tasks (Port 8000)"]
        end

        subgraph PrivDB["Isolated DB Subnets"]
            RDS["RDS PostgreSQL 16 (No Public IP)"]
        end

        ALB -->|"TCP 8000 (ALB SG -> ECS SG)"| ECS
        ECS -->|"TCP 5432 TLS (ECS SG -> RDS SG)"| RDS
        ECS -->|"TCP 443 via NAT or VPC Endpoints"| NAT
        NAT --> IGW
    end
```

`terraform/modules/networking` creates three subnet tiers across `az_count` Availability Zones (default `2`):

| Tier | Route Table | Internet Access | Purpose |
| :--- | :--- | :--- | :--- |
| Public | `aws_route_table.public` | Outbound via Internet Gateway | Hosts ALB and optional NAT Gateway (`map_public_ip_on_launch = false`). |
| Private App | `aws_route_table.private_app` | Outbound via NAT Gateway (or VPC endpoints) | Runs ECS Fargate tasks with `assign_public_ip = false`. |
| Private DB | `aws_route_table.private_db` | None | Hosts RDS PostgreSQL DB subnet group with zero internet routing. |

### NAT Gateway Modes

- `nat_gateway_mode = "single"` (default): One NAT Gateway in AZ 1. Lower cost for dev/staging; cross-AZ traffic applies if tasks in AZ 2 use the NAT in AZ 1.
- `nat_gateway_mode = "per_az"`: One NAT Gateway per AZ for AZ-level egress redundancy.
- `nat_gateway_mode = "none"`: No NAT Gateways. Enable `enable_vpc_endpoints = true` so private Fargate tasks can reach ECR (`ecr.api`, `ecr.dkr`, S3 Gateway), CloudWatch (`logs`), and `secretsmanager` over PrivateLink.

## Request Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant Client
    participant ALB as Application Load Balancer
    participant ECS as FastAPI on ECS Fargate
    participant SM as AWS Secrets Manager
    participant RDS as RDS PostgreSQL

    SM-->>ECS: Inject DB_HOST, DB_PORT, DB_NAME, DB_USERNAME, DB_PASSWORD
    ECS->>RDS: Initialize SQLAlchemy pool (sslmode=require)

    Client->>ALB: HTTPS 443 (or HTTP 80)
    ALB->>ECS: HTTP 8000
    ECS->>RDS: SQL query over TLS
    RDS-->>ECS: Rows
    ECS-->>ALB: JSON + X-Request-ID + X-Process-Time-Ms
    ALB-->>Client: Response
```

## Rolling Deployment Safeguards

`terraform/modules/ecs/main.tf` configures zero-downtime replacement and automatic rollback:
1. `deployment_minimum_healthy_percent = 100` and `deployment_maximum_percent = 200` keep existing tasks serving until replacement tasks pass ALB `/health` checks (`healthy_threshold = 2`).
2. `deregistration_delay = 30` on the target group matches `stopTimeout = 30` on the task definition and `--timeout-graceful-shutdown 30` on Uvicorn. FastAPI's `lifespan` hook disposes the SQLAlchemy pool on exit.
3. `deployment_circuit_breaker { enable = true, rollback = true }` reverts the service to the last healthy revision if new tasks fail container or ALB health checks.
4. `lifecycle { ignore_changes = [task_definition] }` prevents subsequent `terraform apply` runs from overwriting CI/CD-deployed `sha-<commit>` task definition revisions.

## Terraform Module Dependencies

`terraform/main.tf` wires seven modules without circular dependencies:
- `networking` + `ecr` have no module dependencies.
- `rds` depends on `networking` (DB subnets and RDS security group).
- `alb` depends on `networking` (VPC, public subnets, ALB security group).
- `iam` depends on `ecr`, `rds` (secret ARN), and deterministic cluster/service/log-group names.
- `ecs` depends on `networking`, `alb` (target group + listener ARNs so the target group is bound to the ALB before ECS service creation), `iam`, `ecr`, and `rds`.
- `monitoring` depends on `ecs`, `alb`, and `rds`.
