# API Documentation

## Base URL

```
http://localhost:8000/api
```

## Endpoints

### Health Check

```
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "ai-model-processing"
}
```

### Submit Job

```
POST /api/jobs/submit
```

**Request Body:**
```json
{
  "job_id": "job-001",
  "job_name": "pytorch_training",
  "file_location": "s3://bucket/model.pt",
  "file_size": 1073741824,
  "metadata": {}
}
```

**Response:**
```json
{
  "success": true,
  "job_id": "job-001",
  "topic": "model-training",
  "worker_type": "gpu"
}
```

### Get Worker Status

```
GET /api/workers/status
```

**Response:**
```json
{
  "success": true,
  "data": {
    "gpu": {
      "current_capacity": 5,
      "desired_capacity": 5,
      "cpu_utilization": 65.5,
      "status": "healthy"
    }
  }
}
```

### Scale Workers

```
POST /api/workers/scale
```

**Request Body:**
```json
{
  "worker_type": "gpu",
  "desired_capacity": 10
}
```

**Response:**
```json
{
  "success": true,
  "worker_type": "gpu",
  "target_capacity": 10
}
```
