#!/bin/bash

# Create secrets in AWS Secrets Manager
# Run this locally before deploying

REGION="us-east-1"
SECRET_NAME="Heritage-Africa-Content-Intelligence-System/secrets"

echo "🔐 Creating secrets in AWS Secrets Manager..."

# Create the secret with actual values from .env
aws secretsmanager create-secret \
    --name $SECRET_NAME \
    --description "Heritage Africa application secrets" \
    --region $REGION \
    --secret-string '{
        "SECRET_KEY": "django-insecure-heritage-africa-dev-key-change-in-production",
        "DEBUG": "False",
        "ALLOWED_HOSTS": "localhost,127.0.0.1",
        "ANTHROPIC_API_KEY": "your-anthropic-api-key-here",
        "OPUS_MODEL_ID": "claude-opus-4-5-20251101",
        "DB_HOST": "heritage-africa-paa-db.ctykaa40mfqz.us-east-1.rds.amazonaws.com",
        "DB_PORT": "5432",
        "DB_NAME": "postgres",
        "DB_USER": "heritageafrica",
        "DB_PASSWORD": "Fte0en%NnRf#T^pS39ZN",
        "API_TOKEN_DATAFORSEO": "bWdpbGVzQGhlcml0YWdlYWZyaWNhLmNvbTplZTYzZjQwMjJhN2VkMjcz",
        "OPENAI_APIKEY": "your-openai-api-key-here",
        "WEAVIATE_URL": "https://nkwcedzaq96ljvm7bh7xeq.c0.us-west3.gcp.weaviate.cloud",
        "WEAVIATE_API_KEY": "v8bIYMqD9gJiLzd6i2OyEHS7wMB3GfNINjVC",
        "AWS_ACCESS_KEY_ID": "your-aws-access-key-id",
        "AWS_SECRET_ACCESS_KEY": "your-aws-secret-access-key",
        "AWS_DEFAULT_REGION": "us-east-1"
    }'

echo "✅ Secrets created successfully!"
echo "Remember to update the values with your actual credentials"
