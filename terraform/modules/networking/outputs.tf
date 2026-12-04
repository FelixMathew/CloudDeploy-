output "vpc_id" {
  description = "VPC identifier"
  value       = aws_vpc.this.id
}

output "vpc_cidr" {
  description = "VPC IPv4 CIDR block"
  value       = aws_vpc.this.cidr_block
}

output "public_subnet_ids" {
  description = "Public subnet IDs hosting the ALB and NAT Gateways"
  value       = aws_subnet.public[*].id
}

output "private_app_subnet_ids" {
  description = "Private subnet IDs hosting ECS Fargate tasks"
  value       = aws_subnet.private_app[*].id
}

output "private_db_subnet_ids" {
  description = "Isolated private subnet IDs hosting RDS PostgreSQL"
  value       = aws_subnet.private_db[*].id
}

output "alb_security_group_id" {
  description = "Security group ID attached to the Application Load Balancer"
  value       = aws_security_group.alb.id
}

output "ecs_security_group_id" {
  description = "Security group ID attached to ECS Fargate tasks"
  value       = aws_security_group.ecs_tasks.id
}

output "rds_security_group_id" {
  description = "Security group ID attached to RDS PostgreSQL"
  value       = aws_security_group.rds.id
}

output "nat_gateway_ips" {
  description = "Elastic IPs assigned to NAT Gateways"
  value       = aws_eip.nat[*].public_ip
}
