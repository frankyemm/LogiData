variable "aws_region" {
  description = "AWS region"
  default     = "us-east-1"
}

variable "project_prefix" {
  description = "Prefix for resource names"
  default     = "logidata-franky"
}

variable "db_password" {
  description = "Contraseña maestra para RDS y Redshift"
  type        = string
  sensitive   = true
}

variable "my_ip" {
  description = "Tu dirección IP pública para el Security Group (ej. 181.53.x.x)"
  type        = string
}
