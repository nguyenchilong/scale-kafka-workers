import boto3
import time
import logging
from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

@dataclass
class ScalingMetrics:
	worker_type: str
	current_capacity: int
	desired_capacity: int
	max_capacity: int
	min_capacity: int
	cpu_utilization: float
	memory_utilization: float
	queue_length: int
	average_processing_time: float

@dataclass
class ScalingDecision:
	worker_type: str
	action: str
	target_capacity: int
	reason: str
	confidence: float

class AutoScaler:
	"""Auto-scaling system for Kafka workers"""
	
	def __init__(self):
		self.autoscaling = boto3.client('autoscaling')
		self.cloudwatch = boto3.client('cloudwatch')
		
		self.scaling_config = {
			'gpu': {
				'min_capacity': 1,
				'max_capacity': 50,
				'scale_up_threshold': 80,
				'scale_down_threshold': 30,
				'cooldown_period': 300,
				'scale_up_increment': 2,
				'scale_down_increment': 1
			},
			'cpu': {
				'min_capacity': 2,
				'max_capacity': 100,
				'scale_up_threshold': 80,
				'scale_down_threshold': 40,
				'cooldown_period': 180,
				'scale_up_increment': 3,
				'scale_down_increment': 2
			},
			'memory': {
				'min_capacity': 1,
				'max_capacity': 20,
				'scale_up_threshold': 70,
				'scale_down_threshold': 25,
				'cooldown_period': 600,
				'scale_up_increment': 1,
				'scale_down_increment': 1
			}
		}
		
		self.last_scaling_action = {}
		self.scaling_history = []
	
	def collect_metrics(self, worker_type: str) -> ScalingMetrics:
		"""Collect metrics for a worker type"""
		asg_name = f"{worker_type}-worker-asg"
		
		try:
			response = self.autoscaling.describe_auto_scaling_groups(
				AutoScalingGroupNames=[asg_name]
			)
			
			if not response['AutoScalingGroups']:
				raise Exception(f"ASG {asg_name} not found")
			
			asg = response['AutoScalingGroups'][0]
			
			cpu_utilization = self._get_cloudwatch_metric(
				'AWS/EC2',
				'CPUUtilization',
				[{'Name': 'AutoScalingGroupName', 'Value': asg_name}],
				300
			)
			
			return ScalingMetrics(
				worker_type=worker_type,
				current_capacity=len(asg['Instances']),
				desired_capacity=asg['DesiredCapacity'],
				max_capacity=asg['MaxSize'],
				min_capacity=asg['MinSize'],
				cpu_utilization=cpu_utilization or 0,
				memory_utilization=0,
				queue_length=0,
				average_processing_time=0
			)
		
		except Exception as e:
			logger.error(f"Error collecting metrics: {e}")
			raise
	
	def _get_cloudwatch_metric(self, namespace: str, metric_name: str,
	                           dimensions: list, period: int) -> Optional[float]:
		"""Get metric from CloudWatch"""
		try:
			end_time = datetime.utcnow()
			start_time = end_time - timedelta(seconds=period)
			
			response = self.cloudwatch.get_metric_statistics(
				Namespace=namespace,
				MetricName=metric_name,
				Dimensions=dimensions,
				StartTime=start_time,
				EndTime=end_time,
				Period=period,
				Statistics=['Average']
			)
			
			if response['Datapoints']:
				datapoint = max(response['Datapoints'], key=lambda x: x['Timestamp'])
				return datapoint['Average']
			
			return None
		except Exception as e:
			logger.error(f"Error getting CloudWatch metric: {e}")
			return None

class ScalingAPI:
	"""API for scaling operations"""
	
	def __init__(self):
		self.autoscaler = AutoScaler()
	
	def get_worker_status(self) -> Dict:
		"""Get worker status"""
		status = {}
		for worker_type in ['gpu', 'cpu', 'memory']:
			try:
				metrics = self.autoscaler.collect_metrics(worker_type)
				status[worker_type] = {
					'current_capacity': metrics.current_capacity,
					'desired_capacity': metrics.desired_capacity,
					'min_capacity': metrics.min_capacity,
					'max_capacity': metrics.max_capacity,
					'cpu_utilization': metrics.cpu_utilization,
					'status': 'healthy'
				}
			except Exception as e:
				status[worker_type] = {'error': str(e)}
		
		return status
	
	def scale_workers(self, worker_type: str, target_capacity: int) -> Dict:
		"""Scale workers"""
		try:
			asg_name = f"{worker_type}-worker-asg"
			
			self.autoscaler.autoscaling.set_desired_capacity(
				AutoScalingGroupName=asg_name,
				DesiredCapacity=target_capacity,
				HonorCooldown=False
			)
			
			return {
				'success': True,
				'worker_type': worker_type,
				'target_capacity': target_capacity
			}
		except Exception as e:
			return {'success': False, 'error': str(e)}
	
	def get_scaling_history(self, worker_type: Optional[str] = None, limit: int = 50) -> list:
		"""Get scaling history"""
		history = self.autoscaler.scaling_history.copy()
		
		if worker_type:
			history = [h for h in history if h['worker_type'] == worker_type]
		
		return history[:limit]
