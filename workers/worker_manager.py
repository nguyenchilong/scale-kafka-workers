#!/usr/bin/env python3
"""Main worker entry point"""

import json
import logging
import os
import sys
import time
import uuid
import boto3
from kafka import KafkaConsumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WorkerRegistration:
	"""Worker registration and Kafka consumer"""
	
	def __init__(self, worker_type: str):
		self.worker_type = worker_type
		self.instance_id = self._get_instance_id()
		self.kafka_bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092').split(',')
		self.consumer_group = os.getenv('CONSUMER_GROUP', f"{worker_type}-workers")
		self.topics = self._get_worker_topics()
		self.s3_client = boto3.client('s3')
	
	def _get_instance_id(self):
		"""Get EC2 instance ID"""
		try:
			import requests
			response = requests.get(
				'http://169.254.169.254/latest/meta-data/instance-id',
				timeout=5
			)
			return response.text
		except:
			return str(uuid.uuid4())
	
	def _get_worker_topics(self):
		"""Get topics for this worker type"""
		topic_mapping = {
			'gpu': ['model-training', 'inference-gpu'],
			'cpu': ['data-preprocessing', 'inference-cpu'],
			'memory': ['large-model-loading', 'memory-intensive']
		}
		return topic_mapping.get(self.worker_type, [])
	
	def should_process_job(self, job_data):
		"""Check if this worker should process the job"""
		routing_info = job_data.get('routing_info', {})
		required_worker_type = routing_info.get('worker_type')
		
		if required_worker_type and required_worker_type != self.worker_type:
			return False, f"Job requires {required_worker_type} worker"
		
		return True, "Job is compatible"
	
	def process_job(self, job_data):
		"""Process a job"""
		job_id = job_data.get('job_id', 'unknown')
		job_name = job_data.get('job_name', '')
		
		logger.info(f"Processing job {job_id}: {job_name}")
		
		try:
			# Check compatibility
			should_process, reason = self.should_process_job(job_data)
			if not should_process:
				logger.info(f"Skipping job {job_id}: {reason}")
				return True
			
			# Download file from S3
			file_location = job_data.get('file_location')
			if file_location:
				local_file = self._download_file(file_location)
				logger.info(f"Downloaded file to {local_file}")
			
			# Process based on worker type
			if self.worker_type == 'gpu':
				return self._process_gpu_job(job_data)
			elif self.worker_type == 'cpu':
				return self._process_cpu_job(job_data)
			elif self.worker_type == 'memory':
				return self._process_memory_job(job_data)
			
			return True
		
		except Exception as e:
			logger.error(f"Error processing job {job_id}: {e}")
			return False
	
	def _download_file(self, s3_location):
		"""Download file from S3"""
		try:
			bucket, key = s3_location.replace('s3://', '').split('/', 1)
			local_path = f"/tmp/{os.path.basename(key)}"
			self.s3_client.download_file(bucket, key, local_path)
			return local_path
		except Exception as e:
			logger.error(f"Error downloading file: {e}")
			return None
	
	def _process_gpu_job(self, job_data):
		"""Process GPU job"""
		logger.info("Processing GPU job...")
		time.sleep(10)  # Simulate processing
		logger.info("GPU job completed")
		return True
	
	def _process_cpu_job(self, job_data):
		"""Process CPU job"""
		logger.info("Processing CPU job...")
		time.sleep(5)  # Simulate processing
		logger.info("CPU job completed")
		return True
	
	def _process_memory_job(self, job_data):
		"""Process memory job"""
		logger.info("Processing memory job...")
		time.sleep(15)  # Simulate processing
		logger.info("Memory job completed")
		return True
	
	def register_and_start_consuming(self):
		"""Register with Kafka and start consuming"""
		logger.info(f"Starting {self.worker_type} worker on instance {self.instance_id}")
		logger.info(f"Subscribing to topics: {self.topics}")
		
		try:
			consumer = KafkaConsumer(
				*self.topics,
				bootstrap_servers=self.kafka_bootstrap_servers,
				group_id=self.consumer_group,
				client_id=f"{self.worker_type}-{self.instance_id}",
				value_deserializer=lambda m: json.loads(m.decode('utf-8')),
				auto_offset_reset='latest',
				enable_auto_commit=True,
				max_poll_records=1
			)
			
			logger.info("Connected to Kafka successfully")
			
			for message in consumer:
				try:
					logger.info(f"Received message from topic: {message.topic}")
					success = self.process_job(message.value)
					
					if success:
						logger.info("Job processed successfully")
					else:
						logger.error("Job processing failed")
					
					consumer.commit()
				
				except Exception as e:
					logger.error(f"Error processing message: {e}")
		
		except Exception as e:
			logger.error(f"Error starting consumer: {e}")
			raise

def main():
	"""Main entry point"""
	worker_type = os.getenv('WORKER_TYPE')
	if not worker_type:
		logger.error("WORKER_TYPE environment variable not set")
		sys.exit(1)
	
	logger.info(f"Starting {worker_type} worker")
	
	registration = WorkerRegistration(worker_type)
	registration.register_and_start_consuming()

if __name__ == "__main__":
	main()
