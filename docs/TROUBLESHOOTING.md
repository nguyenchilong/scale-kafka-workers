# Troubleshooting Guide

## Common Issues

### Workers Not Starting

**Symptoms:** Auto Scaling Group shows instances but no workers in Kafka

**Solutions:**
1. Check user data script execution:
   ```bash
   ssh ec2-user@<worker-ip>
   sudo cat /var/log/cloud-init-output.log
   ```

2. Check worker service:
   ```bash
   sudo systemctl status kafka-worker
   sudo journalctl -u kafka-worker -f
   ```

3. Verify Kafka connectivity:
   ```bash
   telnet <kafka-broker> 9092
   ```

### Jobs Not Being Processed

**Check:**
1. Kafka consumer groups:
```bash
kafka-consumer-groups --bootstrap-server <kafka> --list
kafka-consumer-groups --bootstrap-server <kafka> --group gpu-workers --describe
```

2. Worker logs for errors
3. Job routing - verify topic assignment

### High Costs

**Reduce:**
1. Lower min_capacity in scaling config
2. Increase scale_down_threshold
3. Use Spot Instances for non-critical workloads

### Upload Failures

**Check:**
1. S3 bucket permissions
2. Lambda function logs
3. CORS configuration
4. File size limits

## Getting Help

- Check logs: `./scripts/health-check.sh`
- Monitor system: `python3 examples/monitor-system.py`
- Run tests: `pytest tests/`
