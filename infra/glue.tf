# La base de datos lógica en Glue Catalog
resource "aws_glue_catalog_database" "bronze_db" {
  name = "${var.project_prefix}_bronze_db"
}

# El Crawler que va a escanear tu bucket Bronze
resource "aws_glue_crawler" "bronze_crawler" {
  name          = "${var.project_prefix}-bronze-crawler"
  database_name = aws_glue_catalog_database.bronze_db.name
  role          = aws_iam_role.glue_role.arn

  s3_target {
    path = "s3://${aws_s3_bucket.bronze.bucket}/transaccional/"
  }
  
  s3_target {
    path = "s3://${aws_s3_bucket.bronze.bucket}/iot/"
  }

  configuration = jsonencode({
    Version = 1.0
    Grouping = {
      TableGroupingPolicy = "CombineCompatibleSchemas"
    }
  })
}
