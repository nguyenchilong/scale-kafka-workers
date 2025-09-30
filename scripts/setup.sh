#!/bin/bash
set -e

echo "AI Model Processing System - Setup"
echo "======================================"

# Check prerequisites
echo "Checking prerequisites..."
command -v terraform >/dev/null 2>&1 || { echo "Terraform required"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Python 3 required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Node.js required"; exit 1; }
command -v aws >/dev/null 2>&1 || { echo "AWS CLI required"; exit 1; }
echo "All prerequisites met!"

# Generate SSH key if needed
if [ ! -f ~/.ssh/ai-processing-key ]; then
    echo "Generating SSH key pair..."
    ssh-keygen -t rsa -b 4096 -f ~/.ssh/ai-processing-key -N ""
    echo "SSH key generated"
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt
pip3 install -r backend/requirements.txt
pip3 install -r workers/requirements.txt

# Install Node dependencies
echo "Installing Node dependencies..."
cd frontend && npm install && cd ..

# Create .env if not exists
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "Please edit .env with your AWS configuration"
fi

# Create terraform.tfvars if not exists
if [ ! -f terraform/terraform.tfvars ]; then
    echo "Creating terraform.tfvars..."
    cp terraform/terraform.tfvars.example terraform/terraform.tfvars
    echo "Please edit terraform/terraform.tfvars with your values"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your AWS details"
echo "2. Edit terraform/terraform.tfvars with your SSH public key"
echo "3. cd terraform && terraform init && terraform apply"
echo "4. ./scripts/deploy.sh"
echo ""
