# 1. El Stream de Kinesis (1 shard es suficiente y barato)
resource "aws_kinesis_stream" "iot_stream" {
  name             = "${var.project_prefix}-iot-stream"
  shard_count      = 1
  retention_period = 24
}

# 2. Empaquetar el código de la Lambda
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "../scripts/lambda_iot.py"
  output_path = "../scripts/lambda_iot.zip"
}

# 3. La Función Lambda
resource "aws_lambda_function" "iot_processor" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = "${var.project_prefix}-iot-processor"
  role             = aws_iam_role.lambda_role.arn
  handler          = "lambda_iot.lambda_handler"
  runtime          = "python3.9"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  environment {
    variables = {
      DYNAMO_TABLE = aws_dynamodb_table.events.name
    }
  }
}

# 4. El Trigger: Conectar Kinesis con Lambda
resource "aws_lambda_event_source_mapping" "kinesis_trigger" {
  event_source_arn  = aws_kinesis_stream.iot_stream.arn
  function_name     = aws_lambda_function.iot_processor.arn
  starting_position = "LATEST"
}

resource "aws_dynamodb_table" "events" {
  name         = "${var.project_prefix}-events"
  billing_mode = "PAY_PER_REQUEST"

  hash_key = "id"

  attribute {
    name = "id"
    type = "S"
  }
}
