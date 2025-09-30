import json
import re
import os
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from kafka import KafkaProducer

logger = logging.getLogger(__name__)

@dataclass
class JobRequirements:
	worker_type: str
	min_cpu: int
	min_memory_gb: int
	min_gpu: int
	estimated_time_minutes: int
	priority: str

@dataclass
class Job:
	job_id: str
	job_name: str
	file_location: str
	file_size: int
	file_type: str
	requirements: JobRequirements
	metadata: Dict

class JobRouter:
	"""Intelligent job routing system"""
	
	def __init__(self, kafka_bootstrap_servers: List[str]):
		self.kafka_producer = KafkaProducer(
			bootstrap_servers=kafka_bootstrap_servers,
			value_serializer=lambda v: json.dumps(v).encode('utf-8'),
			key_serializer=lambda k: k.encode('utf-8') if k else None
		)
		
		self.routing_rules = self._load_routing_rules()
		self.topic_mapping = {
			'gpu': {
				'primary': 'model-training',
				'secondary': ['inference-gpu', 'deep-learning'],
				'fallback': 'gpu-fallback'
			},
			'cpu': {
				'primary': 'data-preprocessing',
				'secondary': ['inference-cpu', 'batch-processing'],
				'fallback': 'cpu-fallback'
			},
			'memory': {
				'primary': 'large-model-loading',
				'secondary': ['memory-intensive', 'big-data-processing'],
				'fallback': 'memory-fallback'
			}
		}
	
	def _load_routing_rules(self) -> Dict:
		"""Load job routing rules"""
		return {
			'file_extensions': {
				'.pt': {'worker_type': 'gpu', 'job_category': 'pytorch_model'},
				'.pth': {'worker_type': 'gpu', 'job_category': 'pytorch_model'},
				'.h5': {'worker_type': 'gpu', 'job_category': 'keras_model'},
				'.pb': {'worker_type': 'gpu', 'job_category': 'tensorflow_model'},
				'.onnx': {'worker_type': 'gpu', 'job_category': 'onnx_model'},
				'.pkl': {'worker_type': 'cpu', 'job_category': 'pickle_data'},
				'.csv': {'worker_type': 'cpu', 'job_category': 'tabular_data'},
				'.parquet': {'worker_type': 'memory', 'job_category': 'big_data'},
				'.json': {'worker_type': 'cpu', 'job_category': 'json_data'},
			},
			'job_patterns': {
				r'.*train.*': {'worker_type': 'gpu', 'priority': 'high'},
				r'.*inference.*': {'worker_type': 'gpu', 'priority': 'medium'},
				r'.*preprocess.*': {'worker_type': 'cpu', 'priority': 'medium'},
				r'.*large.*model.*': {'worker_type': 'memory', 'priority': 'high'},
			},
			'file_size_rules': {
				'small': {'max_size': 100 * 1024 * 1024, 'worker_type': 'cpu'},
				'medium': {'max_size': 1 * 1024 * 1024 * 1024, 'worker_type': 'gpu'},
				'large': {'max_size': 10 * 1024 * 1024 * 1024, 'worker_type': 'memory'},
				'xlarge': {'min_size': 10 * 1024 * 1024 * 1024, 'worker_type': 'memory'}
			}
		}
	
	def analyze_job(self, job_data: Dict) -> Job:
		"""Analyze job and determine requirements"""
		job_name = job_data.get('job_name', '')
		file_location = job_data.get('file_location', '')
		file_size = job_data.get('file_size', 0)
		
		file_extension = self._get_file_extension(file_location)
		worker_type = self._determine_worker_type(job_name, file_extension, file_size)
		requirements = self._get_job_requirements(worker_type, job_name, file_size)
		
		return Job(
			job_id=job_data.get('job_id', ''),
			job_name=job_name,
			file_location=file_location,
			file_size=file_size,
			file_type=file_extension,
			requirements=requirements,
			metadata=job_data
		)
	
	def _get_file_extension(self, file_path: str) -> str:
		"""Extract file extension"""
		if file_path.endswith('.tar.gz'):
			return '.tar.gz'
		parts = file_path.split('.')
		return '.' + parts[-1].lower() if len(parts) > 1 else ''
	
	def _determine_worker_type(self, job_name: str, file_extension: str, file_size: int) -> str:
		"""Determine appropriate worker type"""
		# Priority 1: Job name patterns
		for pattern, config in self.routing_rules['job_patterns'].items():
			if re.match(pattern, job_name.lower()):
				logger.info(f"Matched pattern '{pattern}' -> {config['worker_type']}")
				return config['worker_type']
		
		# Priority 2: File extension
		if file_extension in self.routing_rules['file_extensions']:
			worker_type = self.routing_rules['file_extensions'][file_extension]['worker_type']
			logger.info(f"Matched extension '{file_extension}' -> {worker_type}")
			return worker_type
		
		# Priority 3: File size
		for size_category, config in self.routing_rules['file_size_rules'].items():
			if 'max_size' in config and file_size <= config['max_size']:
				return config['worker_type']
			elif 'min_size' in config and file_size >= config['min_size']:
				return config['worker_type']
		
		return 'cpu'
	
	def _get_job_requirements(self, worker_type: str, job_name: str, file_size: int) -> JobRequirements:
		"""Get job requirements"""
		base_requirements = {
			'gpu': JobRequirements('gpu', 4, 16, 1, 60, 'medium'),
			'cpu': JobRequirements('cpu', 4, 8, 0, 30, 'medium'),
			'memory': JobRequirements('memory', 8, 64, 0, 45, 'medium')
		}
		
		requirements = base_requirements.get(worker_type, base_requirements['cpu'])
		
		# Adjust based on file size
		if file_size > 10 * 1024 * 1024 * 1024:
			requirements.min_memory_gb = max(requirements.min_memory_gb, 128)
			requirements.priority = 'high'
		
		return requirements
	
	def route_job(self, job: Job) -> Tuple[str, str]:
		"""Route job to appropriate Kafka topic"""
		worker_type = job.requirements.worker_type
		topic_config = self.topic_mapping.get(worker_type)
		
		if not topic_config:
			raise ValueError(f"Unknown worker type: {worker_type}")
		
		topic = topic_config['primary']
		routing_key = f"{worker_type}-{job.requirements.priority}-{job.job_id[:8]}"
		
		return topic, routing_key
	
	def send_job(self, job_data: Dict) -> Dict:
		"""Analyze, route, and send job to Kafka"""
		try:
			job = self.analyze_job(job_data)
			topic, routing_key = self.route_job(job)
			
			enriched_job_data = {
				**job_data,
				'routing_info': {
					'worker_type': job.requirements.worker_type,
					'topic': topic,
					'routing_key': routing_key,
					'priority': job.requirements.priority,
					'estimated_processing_time': job.requirements.estimated_time_minutes,
					'requirements': {
						'min_cpu': job.requirements.min_cpu,
						'min_memory_gb': job.requirements.min_memory_gb,
						'min_gpu': job.requirements.min_gpu
					}
				}
			}
			
			future = self.kafka_producer.send(
				topic=topic,
				key=routing_key,
				value=enriched_job_data
			)
			
			record_metadata = future.get(timeout=10)
			
			logger.info(f"Job sent to topic={topic}, partition={record_metadata.partition}")
			
			return {
				'success': True,
				'job_id': job.job_id,
				'topic': topic,
				'partition': record_metadata.partition,
				'offset': record_metadata.offset,
				'worker_type': job.requirements.worker_type
			}
		
		except Exception as e:
			logger.error(f"Error routing job: {e}")
			return {
				'success': False,
				'error': str(e),
				'job_id': job_data.get('job_id', 'unknown')
			}
	
	def get_topic_for_worker_type(self, worker_type: str) -> List[str]:
		"""Get all topics for a worker type"""
		if worker_type not in self.topic_mapping:
			return []
		
		config = self.topic_mapping[worker_type]
		topics = [config['primary']]
		topics.extend(config.get('secondary', []))
		topics.append(config.get('fallback'))
		
		return [t for t in topics if t]
