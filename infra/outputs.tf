output "bronze_bucket" {
  value = aws_s3_bucket.bronze.bucket
}

output "silver_bucket" {
  value = aws_s3_bucket.silver.bucket
}

output "gold_bucket" {
  value = aws_s3_bucket.gold.bucket
}

output "postgres_endpoint" {
  value = aws_db_instance.postgres.endpoint
}

output "redshift_endpoint" {
  description = "URL de conexión para Redshift Serverless"
  value       = aws_redshiftserverless_workgroup.warehouse.endpoint[0].address
}
