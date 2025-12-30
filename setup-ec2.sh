#!/bin/bash

# EC2 Instance Setup Script
# Run this on the EC2 instance after deployment

set -e

echo "🔧 Setting up Heritage Africa on EC2..."

# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install Git
sudo yum install -y git

# Clone repository (you'll need to provide the repo URL)
# git clone <your-repo-url> heritage-africa
# cd heritage-africa

echo "✅ Basic setup complete!"
echo "Next steps:"
echo "1. Clone your repository"
echo "2. Create .env file with AWS Secrets Manager integration"
echo "3. Run docker-compose up -d"
