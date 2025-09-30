import json
import logging
import os
import time
import boto3
from typing import Dict, Any

logger = logging.getLogger(__name__)

class JobProcessor:
	"""Process jobs based on worker type"""
	
	def __init__(self, worker_type: str):
		self.worker_type = worker_type
		self.s3_client = boto3.client('s3')
		self.capabilities = self._load_capabilities()
	
	def _load_capabilities(self) -> Dict:
		"""Load worker capabilities"""
		return {
			'cpu_cores': int(os.getenv('CPU_CORES', '4')),
			'memory_gb': int(os.getenv('MEMORY_GB', '8')),
			'gpu_count': int(os.getenv('GPU_COUNT', '0'))
		}
	
	def can_process_job(self, job_data: Dict) -> tuple[bool, str]:
		"""Check if worker can process this job"""
		routing_info = job_data.get('routing_info', {})
		required_worker_type = routing_info.get('worker_type')
		
		if required_worker_type and required_worker_type != self.worker_type:
			return False, f"Job requires {required_worker_type} worker"
		
		requirements = routing_info.get('requirements', {})
		
		if requirements.get('min_cpu', 0) > self.capabilities['cpu_cores']:
			return False, "Insufficient CPU"
		if requirements.get('min_memory_gb', 0) > self.capabilities['memory_gb']:
			return False, "Insufficient memory"
		if requirements.get('min_gpu', 0) > self.capabilities['gpu_count']:
			return False, "Insufficient GPU"
		
		return True, "Compatible"
	
	def process_job(self, job_data: Dict[str, Any]) -> bool:
		"""Process a job"""
		job_id = job_data.get('job_id', 'unknown')
		logger.info(f"Processing job {job_id}")
		
		try:
			can_process, reason = self.can_process_job(job_data)
			if not can_process:
				logger.info(f"Skipping job {job_id}: {reason}")
				return True
			
			file_location = job_data.get('file_location')
			if file_location:
				local_file = self._download_file(file_location)
				if not local_file:
					return False
			
			if self.worker_type == 'gpu':
				return self._process_gpu_job(job_data)
			elif self.worker_type == 'cpu':
				return self._process_cpu_job(job_data)
			elif self.worker_type == 'memory':
				return self._process_memory_job(job_data)
			
			return False
		
		except Exception as e:
			logger.error(f"Error processing job {job_id}: {e}")
			return False
	
	def _download_file(self, s3_location: str) -> str:
		"""Download file from S3"""
		try:
			bucket, key = s3_location.replace('s3://', '').split('/', 1)
			local_path = f"/tmp/{os.path.basename(key)}"
			
			logger.info(f"Downloading {s3_location}")
			self.s3_client.download_file(bucket, key, local_path)
			return local_path
		except Exception as e:
			logger.error(f"Error downloading file: {e}")
			return None
	
	def _process_gpu_job(self, job_data: Dict) -> bool:
		"""Process GPU job"""
		logger.info("Processing GPU job...")
		
		try:
			# Simulate GPU processing
			import subprocess
			result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
			if result.returncode == 0:
				logger.info("GPU available and processing")
			
			time.sleep(10)
			logger.info("GPU job completed")
			return True
		except Exception as e:
			logger.error(f"GPU job error: {e}")
			return False
	
	def _process_cpu_job(self, job_data: Dict) -> bool:
		"""Process CPU job"""
		logger.info("Processing CPU job...")
		
		try:
			import multiprocessing
			cpu_count = multiprocessing.cpu_count()
			logger.info(f"Using {cpu_count} CPUs")
			
			time.sleep(5)
			logger.info("CPU job completed")
			return True
		except Exception as e:
			logger.error(f"CPU job error: {e}")
			return False
	
	def _process_memory_job(self, job_data: Dict) -> bool:
		"""Process memory-intensive job"""
		logger.info("Processing memory job...")
		
		try:
			import psutil
			memory = psutil.virtual_memory()
			logger.info(f"Available memory: {memory.available / (1024**3):.2f} GB")
			
			time.sleep(15)
			logger.info("Memory job completed")
			return True
		except Exception as e:
			logger.error(f"Memory job error: {e}")
			return False
