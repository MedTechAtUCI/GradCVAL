provider "aws" {
  region = "us-west-1"
}

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/../functions/helloworld.py"
  output_path = "${path.module}/../functions/helloworld.zip"
}


resource "aws_iam_role" "lambda_role" {
  name = "app-python_hello_world_role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}


resource "aws_iam_role_policy_attachment" "lambda_s3_full" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::549276239405:policy/mst-developer-lambda"
}


# ---------- DynamoDB tables ----------
resource "aws_dynamodb_table" "gradcval_users" {
  name         = "gradcval_users"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user_id"

  attribute {
    name = "user_id"
    type = "S"
  }
}

resource "aws_dynamodb_table" "gradcval_records" {
  name         = "gradcval_records"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user_id"
  range_key    = "timestamp"

  attribute {
    name = "user_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "S"
  }
}


# Lets the Lambda read and write both tables
resource "aws_iam_role_policy_attachment" "lambda_dynamodb_access" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::549276239405:policy/dynamodb_permission_for_lambda"
}


resource "aws_lambda_function" "hello_world_py" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = "python_hello_world_func"
  role             = aws_iam_role.lambda_role.arn
  handler          = "helloworld.lambda_handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime          = "python3.11"

  environment {
    variables = {
      USERS_TABLE   = aws_dynamodb_table.gradcval_users.name
      RECORDS_TABLE = aws_dynamodb_table.gradcval_records.name
    }
  }
}

# 5. Expose the function publicly via a Function URL
resource "aws_lambda_function_url" "url" {
  function_name      = aws_lambda_function.hello_world_py.function_name
  authorization_type = "NONE"
}

resource "aws_apigatewayv2_api" "http_api" {
  name          = "python-hello-world-api"
  protocol_type = "HTTP"

  # lets the React app (a different web address) call this API from the browser
  cors_configuration {
    allow_origins = var.frontend_origins
    allow_methods = ["POST", "OPTIONS"]
    allow_headers = ["content-type"]
  }
}

# Connects API Gateway to the Lambda function
resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.hello_world_py.invoke_arn
  payload_format_version = "2.0"
}

# Maps GET /hello to the integration
resource "aws_apigatewayv2_route" "get_hello" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "GET /hello"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# Deploys the API automatically when routes change
resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}

# Allows API Gateway to invoke the function
resource "aws_lambda_permission" "apigw_invoke" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.hello_world_py.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

output "api_url" {
  value = "${aws_apigatewayv2_api.http_api.api_endpoint}/hello"
}