# Monitoring Guide

## CloudWatch Dashboards

### Worker Metrics
- CPU Utilization
- Memory Utilization
- GPU Utilization (GPU workers)
- Active Instance Count

### Kafka Metrics
- Consumer Lag
- Message Throughput
- Topic Partition Distribution

### System Metrics
- Total Jobs Processed
- Average Processing Time
- Success/Failure Rate

## Alerts

### Critical Alerts
- Worker health check failures
- Kafka consumer lag > 1000
- Job failure rate > 10%

### Warning Alerts
- CPU utilization > 80%
- Queue length > 50
- Processing time > 2x average

## Monitoring Tools

### Built-in Dashboard
```bash
# Access at:
http://localhost:3000/monitoring
```
### CLI Monitoring
```bash
python3 examples/monitor-system.py 10
```

### Health Checks
```bash
./scripts/health-check.sh
```
