#!/bin/bash
set -e

echo "Deploying AI Model Processing System"
echo "======================================="

# Deploy infrastructure
echo "Deploying infrastructure..."
cd terraform
terraform init
terraform apply -auto-approve
cd ..

# Package and deploy Lambda functions
echo "Deploying Lambda functions..."
for func in upload-init upload-complete; do
    echo "Deploying $func..."
    cd lambda/$func
    pip3 install -r requirements.txt -t .
    zip -r ${func}.zip . -x "*.pyc" "__pycache__/*"

    aws lambda update-function-code \
        --function-name "ai-model-processing-${func}" \
        --zip-file fileb://${func}.zip || echo "Lambda function not found, skipping..."

    cd ../..
done

# Build frontend
echo "Building frontend..."
cd frontend
npm run build
cd ..

echo ""
echo "Deployment complete!"
echo ""
echo "Services:"
echo "- Backend API: http://localhost:8000"
echo "- Frontend: http://localhost:3000"
echo ""
