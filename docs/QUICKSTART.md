# Quick Start Guide

## Prerequisites

- AWS Account configured
- Terraform installed
- Python 3.8+
- Node.js 16+

## 5-Minute Setup

### 1. Clone and Configure

```bash
git clone https://github.com/nguyenchilong/scale-kafka-workers.git
cd scale-kafka-workers
cp .env.example .env

# Edit .env with your AWS details
```
### 2. Deploy Infrastructure

```bash
cd terraform
terraform init
terraform apply -auto-approve
```

### 3. Start Services

```bash
# Backend
cd backend && python3 main.py &

# Frontend
cd frontend && npm start &
```

### 4. Test

```bash
# Submit a test job
curl -X POST http://localhost:8000/api/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "test-1",
    "job_name": "test_job",
    "file_location": "s3://bucket/file.pt",
    "file_size": 1000000
  }'
```

## Next Steps

- [Architecture Overview](ARCHITECTURE.md)
- [API Documentation](API.md)
- [Deployment Guide](../DEPLOYMENT.md)
