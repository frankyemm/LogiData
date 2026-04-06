# Subimos el script a una carpeta 'scripts' en tu bucket Bronze
resource "aws_s3_object" "bronze_to_silver_script" {
  bucket = aws_s3_bucket.bronze.id
  key    = "scripts/bronze_to_silver.py"
  source = "../scripts/bronze_to_silver.py"
  etag   = filemd5("../scripts/bronze_to_silver.py") # Esto hace que TF detecte si cambias el código
}

# Creamos el Job de Glue
resource "aws_glue_job" "bronze_to_silver" {
  name     = "${var.project_prefix}-bronze-to-silver"
  role_arn = aws_iam_role.glue_role.arn
  
  command {
    name            = "glueetl"
    script_location = "s3://${aws_s3_bucket.bronze.bucket}/${aws_s3_object.bronze_to_silver_script.key}"
    python_version  = "3"
  }

  default_arguments = {
    "--job-language" = "python"
    "--TempDir"      = "s3://${aws_s3_bucket.bronze.bucket}/temp/"
  }

  glue_version = "4.0"
  worker_type  = "G.1X"
  number_of_workers = 2 # Mantenlo en 2 para no gastar dinero a lo tonto
}

resource "aws_s3_object" "silver_to_gold_script" {
  bucket = aws_s3_bucket.bronze.id # Lo guardamos en el mismo sitio
  key    = "scripts/silver_to_gold.py"
  source = "../scripts/silver_to_gold.py"
  etag   = filemd5("../scripts/silver_to_gold.py")
}

resource "aws_glue_job" "silver_to_gold" {
  name     = "${var.project_prefix}-silver-to-gold"
  role_arn = aws_iam_role.glue_role.arn
  
  command {
    name            = "glueetl"
    script_location = "s3://${aws_s3_bucket.bronze.bucket}/${aws_s3_object.silver_to_gold_script.key}"
    python_version  = "3"
  }

  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
}
