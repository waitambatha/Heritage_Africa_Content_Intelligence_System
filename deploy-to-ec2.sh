#!/bin/bash

# Final deployment script for EC2 instance
# Run this on the EC2 instance: ssh -i Heritage-Africa-Content-Intelligence-System-key.pem ec2-user@100.48.78.3

set -e

echo "🚀 Setting up Heritage Africa Content Intelligence System..."

# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker git
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install Python and pip for AWS CLI
sudo yum install -y python3 python3-pip
pip3 install --user boto3

# Clone repository (replace with your actual repo URL)
git clone https://github.com/your-username/Heritage_Africa_Content_Intelligence_System.git
cd Heritage_Africa_Content_Intelligence_System

# Create production docker-compose
cat > docker-compose.prod.yml << 'EOF'
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - AWS_DEFAULT_REGION=us-east-1
    restart: unless-stopped

volumes:
  postgres_data:
EOF

# Build and run
docker-compose -f docker-compose.prod.yml up -d --build

echo "✅ Heritage Africa Content Intelligence System deployed!"
echo "🌐 Access your application at: http://100.48.78.3:8000"
echo "📊 API Documentation: http://100.48.78.3:8000/api/docs/"
