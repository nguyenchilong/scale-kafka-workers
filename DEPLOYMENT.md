# Deployment Guide

## Prerequisites

- AWS Account with admin access
- AWS CLI configured
- Terraform v1.0+
- Python 3.8+
- Node.js 16+

## Step 1: Initial Setup

```bash
# Run setup script
./scripts/setup.sh

# Configure environment
cp .env.example .env
nano .env  # Edit with your values
```

## Step 2: Generate SSH Key

```bash
ssh-keygen -t rsa -b 4096 -f ~/.ssh/ai-processing-key
cat ~/.ssh/ai-processing-key.pub  # Copy for terraform.tfvars
```

## Step 3: Deploy Infrastructure

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

## Step 4: Deploy Lambda Functions

```bash
cd lambda/upload-init
pip3 install -r requirements.txt -t .
zip -r upload-init.zip .
aws lambda create-function \
  --function-name ai-model-processing-upload-init \
  --runtime python3.9 \
  --role <your-lambda-role-arn> \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://upload-init.zip
```

## Step 5: Start Services

```bash
# Backend
cd backend
python3 main.py

# Frontend
cd frontend
npm start
```

## Verification

```bash
# Check workers
curl http://localhost:8000/api/workers/status

# Test upload
curl -X POST http://localhost:8000/api/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"job_id":"test-1","job_name":"test","file_location":"s3://bucket/file","file_size":1000000}'
```

## Cleanup

```bash
./scripts/cleanup.sh
```
