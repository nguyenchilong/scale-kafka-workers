import boto3
import logging
import os
from typing import Optional, Dict, List
import requests

logger = logging.getLogger(__name__)


def get_s3_client():
	"""Get S3 client"""
	return boto3.client('s3', region_name=os.getenv('AWS_REGION', 'us-east-1'))


def get_kafka_bootstrap_servers() -> List[str]:
	"""Get Kafka bootstrap servers from MSK cluster"""
	
	try:
		msk = boto3.client('kafka', region_name=os.getenv('AWS_REGION', 'us-east-1'))
		clusters = msk.list_clusters()
		
		if clusters['ClusterInfoList']:
			cluster_arn = clusters['ClusterInfoList'][0]['ClusterArn']
			bootstrap_servers = msk.get_bootstrap_brokers(ClusterArn=cluster_arn)
			servers = bootstrap_servers['BootstrapBrokerString'].split(',')
			logger.info(f"Found Kafka bootstrap servers: {servers}")
			return servers
		else:
			logger.warning("No MSK clusters found, using localhost")
			return ['localhost:9092']
	
	except Exception as e:
		logger.error(f"Error getting Kafka bootstrap servers: {e}")
		return os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092').split(',')


def get_instance_metadata() -> Optional[Dict]:
	"""Get EC2 instance metadata"""
	
	try:
		# Try to get instance metadata (only works on EC2)
		response = requests.get(
			'http://169.254.169.254/latest/dynamic/instance-identity/document',
			timeout=2
		)
		
		if response.status_code == 200:
			metadata = response.json()
			logger.info(f"Retrieved instance metadata for {metadata.get('instanceId')}")
			return metadata
		
		return None
	
	except Exception as e:
		logger.debug(f"Not running on EC2 or metadata unavailable: {e}")
		return None


def send_sns_notification(topic_arn: str, subject: str, message: str):
	"""Send SNS notification"""
	
	try:
		sns = boto3.client('sns', region_name=os.getenv('AWS_REGION', 'us-east-1'))
		
		response = sns.publish(
			TopicArn=topic_arn,
			Subject=subject,
			Message=message
		)
		
		logger.info(f"Sent SNS notification: {response['MessageId']}")
		return response
	
	except Exception as e:
		logger.error(f"Error sending SNS notification: {e}")
		return None


def get_autoscaling_group_name(worker_type: str) -> str:
	"""Get Auto Scaling Group name for worker type"""
	return f"{worker_type}-worker-asg"


def get_cloudwatch_log_group() -> str:
	"""Get CloudWatch log group name"""
	return os.getenv('CLOUDWATCH_LOG_GROUP', '/aws/ec2/kafka-worker')


def get_parameter_store_value(parameter_name: str) -> Optional[str]:
	"""Get value from Systems Manager Parameter Store"""
	
	try:
		ssm = boto3.client('ssm', region_name=os.getenv('AWS_REGION', 'us-east-1'))
		
		response = ssm.get_parameter(
			Name=parameter_name,
			WithDecryption=True
		)
		
		return response['Parameter']['Value']
	
	except Exception as e:
		logger.error(f"Error getting parameter {parameter_name}: {e}")
		return None
