output "db_instance_id" {
  description = "RDS instance identifier"
  value       = aws_db_instance.this.id
}

output "db_instance_arn" {
  description = "RDS instance ARN"
  value       = aws_db_instance.this.arn
}

output "db_address" {
  description = "RDS hostname without port"
  value       = aws_db_instance.this.address
}

output "db_endpoint" {
  description = "RDS endpoint including port"
  value       = aws_db_instance.this.endpoint
}

output "db_port" {
  description = "RDS listening port"
  value       = aws_db_instance.this.port
}

output "db_name" {
  description = "PostgreSQL database name"
  value       = aws_db_instance.this.db_name
}

output "secret_arn" {
  description = "ARN of the AWS Secrets Manager secret storing DB credentials"
  value       = aws_secretsmanager_secret.db_credentials.arn
}

output "secret_name" {
  description = "Name of the AWS Secrets Manager secret storing DB credentials"
  value       = aws_secretsmanager_secret.db_credentials.name
}

output "secret_version_id" {
  description = "Version ID ensuring secret payload is populated before ECS consumes it"
  value       = aws_secretsmanager_secret_version.db_credentials.version_id
}
