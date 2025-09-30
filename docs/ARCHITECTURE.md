# System Architecture

## Overview
The AI Model Processing System uses a distributed architecture with intelligent job routing and auto-scaling workers.
## Architecture Overview
```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   Frontend      │────│  API Gateway │────│   Lambda        │
│   (React)       │    │              │    │   Functions     │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                    │
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   Monitoring    │────│   Backend    │────│   S3 Bucket     │
│   Dashboard     │    │   (Flask)    │    │   (Files)       │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                    │
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│  GPU Workers    │────│    Kafka     │────│  CPU Workers    │
│  Auto-Scaling   │    │   (MSK)      │    │  Auto-Scaling   │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                    │
												┌──────────────┐    ┌─────────────────┐
												│ CloudWatch   │────│ Memory Workers  │
												│ Monitoring   │    │ Auto-Scaling    │
												└──────────────┘    └─────────────────┘
```

## Components

### 1. Upload Layer
- **Frontend**: React application for file uploads
- **API Gateway**: Routes requests to Lambda
- **Lambda Functions**: Handle multipart S3 uploads

### 2. Routing Layer
- **Job Router**: Analyzes jobs and determines worker type
- **Kafka**: Message queue for reliable job distribution

### 3. Processing Layer
- **GPU Workers**: Model training and inference
- **CPU Workers**: Data preprocessing
- **Memory Workers**: Large dataset processing

### 4. Scaling Layer
- **Auto Scaler**: Monitors metrics and scales workers
- **CloudWatch**: Collects and stores metrics

## Data Flow

```
User Upload → S3 → Lambda → Kafka Topic → Worker → Processing → Complete
                                ↓
                           Job Router
                       (Intelligent Routing)
```

## Scaling Strategy

- **Metrics-Based**: CPU, memory, queue length
- **Predictive**: Based on historical patterns
- **Cost-Optimized**: Scales down during idle periods
