import boto3
import json
import os
from botocore.exceptions import ClientError

def get_secret(secret_name, region_name="us-east-1"):
    """Retrieve secret from AWS Secrets Manager"""
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )
    
    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
        secret = get_secret_value_response['SecretString']
        return json.loads(secret)
    except ClientError as e:
        print(f"Error retrieving secret: {e}")
        return None

def load_secrets():
    """Load secrets and set environment variables"""
    secrets = get_secret("Heritage-Africa-Content-Intelligence-System/secrets")
    
    if secrets:
        for key, value in secrets.items():
            os.environ[key] = value
        return True
    return False
