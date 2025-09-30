#!/bin/bash
set -e

echo "Cleaning up AI Model Processing System"
echo "========================================="

read -p "This will destroy all resources. Continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "Cleanup cancelled"
    exit 0
fi

# Destroy Terraform resources
echo "Destroying infrastructure..."
cd terraform
terraform destroy -auto-approve
cd ..

# Clean up S3 bucket
echo "Cleaning S3 bucket..."
BUCKET_NAME=$(terraform -chdir=terraform output -raw s3_bucket_name 2>/dev/null || echo "")
if [ ! -z "$BUCKET_NAME" ]; then
    aws s3 rm s3://$BUCKET_NAME --recursive
    aws s3 rb s3://$BUCKET_NAME
fi

# Delete Lambda functions
echo "Deleting Lambda functions..."
aws lambda delete-function --function-name ai-model-processing-upload-init 2>/dev/null || true
aws lambda delete-function --function-name ai-model-processing-upload-complete 2>/dev/null || true

echo ""
echo "Cleanup complete!"
