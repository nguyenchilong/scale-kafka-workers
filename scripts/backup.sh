#!/bin/bash

set -e

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
S3_BACKUP_BUCKET="${S3_BACKUP_BUCKET:-}"

echo "AI Model Processing System - Backup"
echo "======================================"
echo "Timestamp: $TIMESTAMP"
echo ""

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup Terraform state
backup_terraform() {
    echo "Backing up Terraform state..."

    if [ -f "terraform/terraform.tfstate" ]; then
        cp terraform/terraform.tfstate "$BACKUP_DIR/terraform-${TIMESTAMP}.tfstate"
        echo "Terraform state backed up"
    else
        echo "No Terraform state found"
    fi
}

# Backup configuration
backup_config() {
    echo "Backing up configuration..."

    tar -czf "$BACKUP_DIR/config-${TIMESTAMP}.tar.gz" \
        .env \
        config/ \
        terraform/terraform.tfvars \
        2>/dev/null || echo "Some config files missing"

    echo "Configuration backed up"
}

# Backup database (if using RDS)
backup_database() {
    echo "Backing up database..."

    if [ ! -z "$DB_INSTANCE_ID" ]; then
        aws rds create-db-snapshot \
            --db-instance-identifier "$DB_INSTANCE_ID" \
            --db-snapshot-identifier "backup-${TIMESTAMP}" \
            --tags Key=Backup,Value=Automated

        echo "Database snapshot created"
    else
        echo "No database configured"
    fi
}

# Backup S3 bucket metadata
backup_s3_metadata() {
    echo "Backing up S3 metadata..."

    S3_BUCKET=$(terraform -chdir=terraform output -raw s3_bucket_name 2>/dev/null || echo "")

    if [ ! -z "$S3_BUCKET" ]; then
        aws s3 ls s3://$S3_BUCKET --recursive > "$BACKUP_DIR/s3-inventory-${TIMESTAMP}.txt"
        echo "S3 metadata backed up"
    else
        echo "S3 bucket not found"
    fi
}

# Upload to S3
upload_to_s3() {
    if [ ! -z "$S3_BACKUP_BUCKET" ]; then
        echo "Uploading backups to S3..."

        aws s3 sync "$BACKUP_DIR" "s3://$S3_BACKUP_BUCKET/backups/" \
            --exclude "*" \
            --include "*-${TIMESTAMP}*"

        echo "Backups uploaded to S3"
    fi
}

# Cleanup old backups
cleanup_old_backups() {
    echo "Cleaning up old backups..."

    # Keep last 7 days of backups
    find "$BACKUP_DIR" -name "*.tar.gz" -mtime +7 -delete
    find "$BACKUP_DIR" -name "*.tfstate" -mtime +7 -delete
    find "$BACKUP_DIR" -name "*.txt" -mtime +7 -delete

    echo "Old backups cleaned up"
}

# Main backup
main() {
    backup_terraform
    backup_config
    backup_database
    backup_s3_metadata
    upload_to_s3
    cleanup_old_backups

    echo ""
    echo "Backup completed successfully"
    echo "Location: $BACKUP_DIR"

    ls -lh "$BACKUP_DIR"/*-${TIMESTAMP}* 2>/dev/null || true
}

main "$@"
