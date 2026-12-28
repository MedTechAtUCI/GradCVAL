# ============================================================
# GradCivo game: start + submit Lambdas
# ============================================================

variable "images_bucket" {
  description = "S3 bucket holding the sack images"
  type        = string
  default     = "jayden-test-bucket-549276239405-us-west-2-an"
}

variable "images_bucket_region" {
  description = "Region of the images bucket (signed links fail if this is wrong)"
  type        = string
  default     = "us-west-2"
}

variable "frontend_origins" {
  description = "Web addresses allowed to call the API from a browser (CORS)"
  type        = list(string)
  default     = ["http://localhost:5173"]
}

# ---------- 1. Zip the three Python files together ----------
data "archive_file" "game_zip" {
  type        = "zip"
  output_path = "${path.module}/build/game.zip"

  source {
    content  = file("${path.module}/../functions/start.py")
    filename = "start.py"
  }
  source {
    content  = file("${path.module}/../functions/submit.py")
    filename = "submit.py"
  }
  source {
    content  = file("${path.module}/../functions/experiment.py")
    filename = "experiment.py"
  }
}

# ---------- 2. Permissions for the game Lambdas ----------
resource "aws_iam_role" "game_role" {
  name = "gradcval-game-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

# CloudWatch logs (print() output and errors)
resource "aws_iam_role_policy_attachment" "game_logs" {
  role       = aws_iam_role.game_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Only what the code uses: the two tables and reading images
resource "aws_iam_role_policy" "game_access" {
  name = "gradcval-game-access"
  role = aws_iam_role.game_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"]
        Resource = aws_dynamodb_table.gradcval_users.arn
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:PutItem"]
        Resource = aws_dynamodb_table.gradcval_records.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "arn:aws:s3:::${var.images_bucket}/*"
      }
    ]
  })
}

# ---------- 3. The two Lambdas ----------
resource "aws_lambda_function" "start" {
  function_name    = "gradcval-start"
  filename         = data.archive_file.game_zip.output_path
  source_code_hash = data.archive_file.game_zip.output_base64sha256
  handler          = "start.lambda_handler"
  runtime          = "python3.11"
  role             = aws_iam_role.game_role.arn
  timeout          = 10

  environment {
    variables = {
      USERS_TABLE          = aws_dynamodb_table.gradcval_users.name
      IMAGES_BUCKET        = var.images_bucket
      IMAGES_BUCKET_REGION = var.images_bucket_region
    }
  }
}

resource "aws_lambda_function" "submit" {
  function_name    = "gradcval-submit"
  filename         = data.archive_file.game_zip.output_path
  source_code_hash = data.archive_file.game_zip.output_base64sha256
  handler          = "submit.lambda_handler"
  runtime          = "python3.11"
  role             = aws_iam_role.game_role.arn
  timeout          = 10

  environment {
    variables = {
      USERS_TABLE   = aws_dynamodb_table.gradcval_users.name
      RECORDS_TABLE = aws_dynamodb_table.gradcval_records.name
    }
  }
}

# ---------- 4. API routes: POST /start and POST /submit ----------
resource "aws_apigatewayv2_integration" "start" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.start.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_integration" "submit" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.submit.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "start" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /start"
  target    = "integrations/${aws_apigatewayv2_integration.start.id}"
}

resource "aws_apigatewayv2_route" "submit" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /submit"
  target    = "integrations/${aws_apigatewayv2_integration.submit.id}"
}

# Let API Gateway call each Lambda
resource "aws_lambda_permission" "start_invoke" {
  statement_id  = "AllowAPIGatewayInvokeStart"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.start.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

resource "aws_lambda_permission" "submit_invoke" {
  statement_id  = "AllowAPIGatewayInvokeSubmit"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.submit.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

# ---------- 5. URLs for the frontend ----------
output "start_url" {
  value = "${aws_apigatewayv2_api.http_api.api_endpoint}/start"
}

output "submit_url" {
  value = "${aws_apigatewayv2_api.http_api.api_endpoint}/submit"
}
