#!/bin/bash

set -e

# Update system
yum update -y

# Install dependencies
yum install -y java-11-amazon-corretto docker python3 python3-pip git aws-cli

# Start Docker
systemctl start docker
systemctl enable docker
usermod -a -G docker ec2-user

# Install Python packages
pip3 install kafka-python boto3 requests psutil

# Set environment variables
export WORKER_TYPE="${worker_name}"
export KAFKA_BOOTSTRAP_SERVERS="${kafka_bootstrap_servers}"
export KAFKA_TOPICS="${kafka_topics}"
export CONSUMER_GROUP="${consumer_group}"
export S3_BUCKET_NAME="${s3_bucket_name}"
export CPU_CORES="${cpu_cores}"
export MEMORY_GB="${memory_gb}"
export GPU_COUNT="${gpu_count}"

# Save to /etc/environment
cat > /etc/environment << EOF
WORKER_TYPE=${worker_name}
KAFKA_BOOTSTRAP_SERVERS=${kafka_bootstrap_servers}
KAFKA_TOPICS=${kafka_topics}
CONSUMER_GROUP=${consumer_group}
S3_BUCKET_NAME=${s3_bucket_name}
CPU_CORES=${cpu_cores}
MEMORY_GB=${memory_gb}
GPU_COUNT=${gpu_count}
AWS_DEFAULT_REGION=us-east-1
EOF

# Create worker directory
mkdir -p /opt/kafka-worker
cd /opt/kafka-worker

# Create worker script
cat > /opt/kafka-worker/worker.py << 'WORKER_EOF'
import json
import logging
import os
import time
import boto3
from kafka import KafkaConsumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KafkaWorker:
    def __init__(self):
        self.worker_type = os.getenv('WORKER_TYPE')
        self.kafka_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS').split(',')
        self.topics = os.getenv('KAFKA_TOPICS').split(',')
        self.consumer_group = os.getenv('CONSUMER_GROUP')
        self.s3_client = boto3.client('s3')

    def process_job(self, job_data):
        """Process a job"""
        job_id = job_data.get('job_id', 'unknown')
        logger.info(f"Processing job {job_id}")

        try:
            # Download file from S3
            file_location = job_data.get('file_location')
            if file_location:
                self._download_file(file_location)

            # Simulate processing
            time.sleep(5)

            logger.info(f"Job {job_id} completed")
            return True

        except Exception as e:
            logger.error(f"Error processing job {job_id}: {e}")
            return False

    def _download_file(self, s3_location):
        """Download file from S3"""
        bucket, key = s3_location.replace('s3://', '').split('/', 1)
        local_path = f"/tmp/{os.path.basename(key)}"
        self.s3_client.download_file(bucket, key, local_path)
        logger.info(f"Downloaded {s3_location}")
        return local_path

    def run(self):
        """Main worker loop"""
        logger.info(f"Starting {self.worker_type} worker")
        logger.info(f"Topics: {self.topics}")

        consumer = KafkaConsumer(
            *self.topics,
            bootstrap_servers=self.kafka_servers,
            group_id=self.consumer_group,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            auto_offset_reset='latest',
            enable_auto_commit=True
        )

        logger.info("Connected to Kafka")

        for message in consumer:
            try:
                logger.info(f"Received message from {message.topic}")
                success = self.process_job(message.value)

                if success:
                    logger.info("Job processed successfully")
                else:
                    logger.error("Job processing failed")

            except Exception as e:
                logger.error(f"Error: {e}")

if __name__ == "__main__":
    worker = KafkaWorker()
    worker.run()
WORKER_EOF

# Install GPU drivers if needed
if [ ${gpu_count} -gt 0 ]; then
    echo "Installing GPU drivers..."
    yum install -y kernel-devel-$(uname -r) kernel-headers-$(uname -r) gcc make

    cd /tmp
    wget https://us.download.nvidia.com/tesla/470.57.02/NVIDIA-Linux-x86_64-470.57.02.run
    chmod +x NVIDIA-Linux-x86_64-470.57.02.run
    ./NVIDIA-Linux-x86_64-470.57.02.run --silent --dkms

    pip3 install torch torchvision --index-url https://download.pytorch.org/whl/cu118
fi

# Create systemd service
cat > /etc/systemd/system/kafka-worker.service << EOF
[Unit]
Description=Kafka Worker Service
After=network.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/opt/kafka-worker
ExecStart=/usr/bin/python3 /opt/kafka-worker/worker.py
Restart=always
RestartSec=30
Environment=WORKER_TYPE=${worker_name}

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
systemctl daemon-reload
systemctl enable kafka-worker.service
systemctl start kafka-worker.service

echo "Worker setup completed!"
