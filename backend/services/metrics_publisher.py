import boto3
import psutil
import time
import logging
from typing import Dict, List, Optional
from datetime import datetime
import os

logger = logging.getLogger(__name__)


class MetricsPublisher:
	"""Publishes custom metrics to CloudWatch"""
	
	def __init__(self):
		self.cloudwatch = boto3.client('cloudwatch')
		self.namespace = os.getenv('METRICS_NAMESPACE', 'AI-Model-Processing')
	
	def publish_worker_metrics(self, worker_id: str, worker_type: str, metrics: Dict):
		"""Publish worker-specific metrics"""
		
		try:
			metric_data = [
				{
					'MetricName': 'WorkerCPUUtilization',
					'Value': metrics.get('cpu_utilization', 0),
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'WorkerId', 'Value': worker_id}
					]
				},
				{
					'MetricName': 'WorkerMemoryUtilization',
					'Value': metrics.get('memory_utilization', 0),
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'WorkerId', 'Value': worker_id}
					]
				}
			]
			
			# Add GPU metrics if available
			if metrics.get('gpu_utilization') is not None:
				metric_data.append({
					'MetricName': 'WorkerGPUUtilization',
					'Value': metrics['gpu_utilization'],
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'WorkerId', 'Value': worker_id}
					]
				})
			
			self.cloudwatch.put_metric_data(
				Namespace=self.namespace,
				MetricData=metric_data
			)
			
			logger.debug(f"Published metrics for worker {worker_id}")
		
		except Exception as e:
			logger.error(f"Error publishing worker metrics: {e}")
	
	def publish_system_metrics(self):
		"""Publish system-wide metrics"""
		
		try:
			# System metrics
			cpu_percent = psutil.cpu_percent(interval=1)
			memory = psutil.virtual_memory()
			disk = psutil.disk_usage('/')
			
			metric_data = [
				{
					'MetricName': 'SystemCPUUtilization',
					'Value': cpu_percent,
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow()
				},
				{
					'MetricName': 'SystemMemoryUtilization',
					'Value': memory.percent,
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow()
				},
				{
					'MetricName': 'SystemDiskUtilization',
					'Value': disk.percent,
					'Unit': 'Percent',
					'Timestamp': datetime.utcnow()
				}
			]
			
			self.cloudwatch.put_metric_data(
				Namespace=self.namespace,
				MetricData=metric_data
			)
			
			logger.debug("Published system metrics")
		
		except Exception as e:
			logger.error(f"Error publishing system metrics: {e}")
	
	def publish_job_metrics(self, job_id: str, worker_type: str,
	                        processing_time: float, success: bool):
		"""Publish job processing metrics"""
		
		try:
			metric_data = [
				{
					'MetricName': 'JobProcessingTime',
					'Value': processing_time,
					'Unit': 'Seconds',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'Status', 'Value': 'success' if success else 'failed'}
					]
				},
				{
					'MetricName': 'JobCount',
					'Value': 1,
					'Unit': 'Count',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'Status', 'Value': 'success' if success else 'failed'}
					]
				}
			]
			
			self.cloudwatch.put_metric_data(
				Namespace=self.namespace,
				MetricData=metric_data
			)
			
			logger.debug(f"Published job metrics for {job_id}")
		
		except Exception as e:
			logger.error(f"Error publishing job metrics: {e}")
	
	def publish_scaling_metrics(self, worker_type: str, action: str,
	                            from_capacity: int, to_capacity: int):
		"""Publish scaling event metrics"""
		
		try:
			metric_data = [
				{
					'MetricName': 'ScalingEvent',
					'Value': 1,
					'Unit': 'Count',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type},
						{'Name': 'Action', 'Value': action}
					]
				},
				{
					'MetricName': 'WorkerCapacity',
					'Value': to_capacity,
					'Unit': 'Count',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'WorkerType', 'Value': worker_type}
					]
				}
			]
			
			self.cloudwatch.put_metric_data(
				Namespace=self.namespace,
				MetricData=metric_data
			)
			
			logger.info(f"Published scaling metrics: {worker_type} {action} {from_capacity}->{to_capacity}")
		
		except Exception as e:
			logger.error(f"Error publishing scaling metrics: {e}")
	
	def publish_kafka_metrics(self, topic: str, partition: int,
	                          lag: int, messages: int):
		"""Publish Kafka queue metrics"""
		
		try:
			metric_data = [
				{
					'MetricName': 'KafkaConsumerLag',
					'Value': lag,
					'Unit': 'Count',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'Topic', 'Value': topic},
						{'Name': 'Partition', 'Value': str(partition)}
					]
				},
				{
					'MetricName': 'KafkaQueueLength',
					'Value': messages,
					'Unit': 'Count',
					'Timestamp': datetime.utcnow(),
					'Dimensions': [
						{'Name': 'Topic', 'Value': topic}
					]
				}
			]
			
			self.cloudwatch.put_metric_data(
				Namespace=self.namespace,
				MetricData=metric_data
			)
			
			logger.debug(f"Published Kafka metrics for topic {topic}")
		
		except Exception as e:
			logger.error(f"Error publishing Kafka metrics: {e}")
	
	def get_metrics(self, metric_name: str, worker_type: Optional[str] = None,
	                hours: int = 1) -> List[Dict]:
		"""Retrieve metrics from CloudWatch"""
		
		try:
			from datetime import timedelta
			
			end_time = datetime.utcnow()
			start_time = end_time - timedelta(hours=hours)
			
			dimensions = []
			if worker_type:
				dimensions.append({'Name': 'WorkerType', 'Value': worker_type})
			
			response = self.cloudwatch.get_metric_statistics(
				Namespace=self.namespace,
				MetricName=metric_name,
				Dimensions=dimensions,
				StartTime=start_time,
				EndTime=end_time,
				Period=300,  # 5 minutes
				Statistics=['Average', 'Maximum', 'Minimum']
			)
			
			return response.get('Datapoints', [])
		
		except Exception as e:
			logger.error(f"Error retrieving metrics: {e}")
			return []


class MetricsCollector:
	"""Collects metrics periodically"""
	
	def __init__(self, publisher: MetricsPublisher):
		self.publisher = publisher
		self.running = False
	
	def start(self, interval: int = 60):
		"""Start collecting metrics"""
		import threading
		
		self.running = True
		
		def collect_loop():
			while self.running:
				try:
					self.publisher.publish_system_metrics()
				except Exception as e:
					logger.error(f"Error in metrics collection loop: {e}")
				
				time.sleep(interval)
		
		thread = threading.Thread(target=collect_loop, daemon=True)
		thread.start()
		
		logger.info("Metrics collector started")
	
	def stop(self):
		"""Stop collecting metrics"""
		self.running = False
		logger.info("Metrics collector stopped")
