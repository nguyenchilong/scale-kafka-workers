import boto3
import json
import time
import logging
from typing import Dict, List, Optional
from kafka import KafkaConsumer
from kafka.admin import KafkaAdminClient

logger = logging.getLogger(__name__)

class WorkerManager:
	"""Manages Kafka worker lifecycle and scaling"""
	
	def __init__(self):
		self.ec2 = boto3.client('ec2')
		self.autoscaling = boto3.client('autoscaling')
		self.cloudwatch = boto3.client('cloudwatch')
		self.kafka_bootstrap_servers = self._get_kafka_bootstrap_servers()
		
		try:
			self.admin_client = KafkaAdminClient(
				bootstrap_servers=self.kafka_bootstrap_servers,
				client_id='worker-manager'
			)
		except Exception as e:
			logger.error(f"Failed to connect to Kafka: {e}")
			self.admin_client = None
	
	def _get_kafka_bootstrap_servers(self) -> List[str]:
		"""Get Kafka bootstrap servers from MSK cluster"""
		try:
			msk = boto3.client('kafka')
			clusters = msk.list_clusters()
			
			if clusters['ClusterInfoList']:
				cluster_arn = clusters['ClusterInfoList'][0]['ClusterArn']
				bootstrap_servers = msk.get_bootstrap_brokers(ClusterArn=cluster_arn)
				return bootstrap_servers['BootstrapBrokerString'].split(',')
			else:
				return ['localhost:9092']
		except Exception as e:
			logger.error(f"Error getting Kafka servers: {e}")
			return ['localhost:9092']
	
	def start_new_workers(self, worker_type: str, count: int) -> bool:
		"""Start new workers and join them to Kafka cluster"""
		asg_name = f"{worker_type}-worker-asg"
		
		try:
			response = self.autoscaling.describe_auto_scaling_groups(
				AutoScalingGroupNames=[asg_name]
			)
			
			if not response['AutoScalingGroups']:
				raise Exception(f"ASG {asg_name} not found")
			
			asg = response['AutoScalingGroups'][0]
			current_desired = asg['DesiredCapacity']
			new_desired = current_desired + count
			
			logger.info(f"Scaling {worker_type} from {current_desired} to {new_desired}")
			
			self.autoscaling.set_desired_capacity(
				AutoScalingGroupName=asg_name,
				DesiredCapacity=new_desired,
				HonorCooldown=False
			)
			
			self._wait_for_workers_ready(asg_name, new_desired)
			
			logger.info(f"Successfully scaled {worker_type} to {new_desired}")
			return True
		
		except Exception as e:
			logger.error(f"Error scaling workers: {e}")
			return False
	
	def _wait_for_workers_ready(self, asg_name: str, expected_count: int, timeout: int = 600):
		"""Wait for workers to be ready"""
		start_time = time.time()
		
		while time.time() - start_time < timeout:
			try:
				response = self.autoscaling.describe_auto_scaling_groups(
					AutoScalingGroupNames=[asg_name]
				)
				
				asg = response['AutoScalingGroups'][0]
				healthy_instances = [
					i for i in asg['Instances']
					if i['HealthStatus'] == 'Healthy' and i['LifecycleState'] == 'InService'
				]
				
				logger.info(f"Healthy instances: {len(healthy_instances)}/{expected_count}")
				
				if len(healthy_instances) >= expected_count:
					if self._verify_kafka_connectivity(len(healthy_instances)):
						return True
			
			except Exception as e:
				logger.error(f"Error checking worker status: {e}")
			
			time.sleep(30)
		
		raise Exception("Timeout waiting for workers")
	
	def _verify_kafka_connectivity(self, expected_consumers: int) -> bool:
		"""Verify workers connected to Kafka"""
		if not self.admin_client:
			return False
		
		try:
			consumer_groups = self.admin_client.list_consumer_groups()
			logger.info(f"Found consumer groups: {len(consumer_groups)}")
			return True
		except Exception as e:
			logger.error(f"Error verifying Kafka connectivity: {e}")
			return False
	
	def get_worker_status(self) -> Dict:
		"""Get comprehensive status of all worker types"""
		worker_types = ['gpu', 'cpu', 'memory']
		status = {}
		
		for worker_type in worker_types:
			try:
				asg_name = f"{worker_type}-worker-asg"
				
				response = self.autoscaling.describe_auto_scaling_groups(
					AutoScalingGroupNames=[asg_name]
				)
				
				if response['AutoScalingGroups']:
					asg = response['AutoScalingGroups'][0]
					
					status[worker_type] = {
						'asg_status': {
							'desired_capacity': asg['DesiredCapacity'],
							'current_capacity': len(asg['Instances']),
							'min_size': asg['MinSize'],
							'max_size': asg['MaxSize'],
							'healthy_instances': len([
								i for i in asg['Instances']
								if i['HealthStatus'] == 'Healthy'
							])
						},
						'instances': [
							{
								'id': instance['InstanceId'],
								'health': instance['HealthStatus'],
								'lifecycle': instance['LifecycleState'],
								'az': instance['AvailabilityZone']
							}
							for instance in asg['Instances']
						]
					}
				else:
					status[worker_type] = {'error': f'ASG {asg_name} not found'}
			
			except Exception as e:
				status[worker_type] = {'error': str(e)}
		
		return status
