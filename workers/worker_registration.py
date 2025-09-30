import json
import logging
import os
import uuid
import requests
from kafka import KafkaConsumer
from job_processor import JobProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WorkerRegistration:
	"""Worker registration and Kafka consumer management"""
	
	def __init__(self, worker_type: str):
		self.worker_type = worker_type
		self.instance_id = self._get_instance_id()
		self.kafka_bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092').split(',')
		self.consumer_group = os.getenv('CONSUMER_GROUP', f"{worker_type}-workers")
		self.topics = self._get_worker_topics()
		self.processor = JobProcessor(worker_type)
	
	def _get_instance_id(self) -> str:
		"""Get EC2 instance ID from metadata"""
		try:
			response = requests.get(
				'http://169.254.169.254/latest/meta-data/instance-id',
				timeout=5
			)
			return response.text
		except:
			return str(uuid.uuid4())
	
	def _get_worker_topics(self) -> list:
		"""Get Kafka topics for this worker type"""
		topic_mapping = {
			'gpu': ['model-training', 'inference-gpu'],
			'cpu': ['data-preprocessing', 'inference-cpu'],
			'memory': ['large-model-loading', 'memory-intensive']
		}
		return topic_mapping.get(self.worker_type, [])
	
	def register_and_start_consuming(self):
		"""Register with Kafka and start consuming messages"""
		logger.info(f"Starting {self.worker_type} worker on instance {self.instance_id}")
		logger.info(f"Kafka servers: {self.kafka_bootstrap_servers}")
		logger.info(f"Topics: {self.topics}")
		logger.info(f"Consumer group: {self.consumer_group}")
		
		try:
			consumer = KafkaConsumer(
				*self.topics,
				bootstrap_servers=self.kafka_bootstrap_servers,
				group_id=self.consumer_group,
				client_id=f"{self.worker_type}-{self.instance_id}",
				value_deserializer=lambda m: json.loads(m.decode('utf-8')),
				auto_offset_reset='latest',
				enable_auto_commit=True,
				max_poll_records=1,
				session_timeout_ms=30000,
				heartbeat_interval_ms=10000
			)
			
			logger.info("Successfully connected to Kafka")
			logger.info(f"Subscribed to: {consumer.subscription()}")
			
			self._consume_loop(consumer)
		
		except Exception as e:
			logger.error(f"Error starting consumer: {e}")
			raise
	
	def _consume_loop(self, consumer):
		"""Main message consumption loop"""
		logger.info("Starting message consumption loop...")
		
		try:
			for message in consumer:
				try:
					logger.info(f"Received message from {message.topic}, partition {message.partition}, offset {message.offset}")
					
					success = self.processor.process_job(message.value)
					
					if success:
						logger.info("Job processed successfully")
					else:
						logger.error("Job processing failed")
					
					consumer.commit()
				
				except Exception as e:
					logger.error(f"Error processing message: {e}")
		
		except KeyboardInterrupt:
			logger.info("Shutting down consumer...")
		except Exception as e:
			logger.error(f"Consumer error: {e}")
		finally:
			consumer.close()
			logger.info("Consumer closed")
