import json
import boto3
import uuid
import os
from datetime import datetime

s3_client = boto3.client('s3')
sns_client = boto3.client('sns')

def lambda_handler(event, context):
	"""Complete multipart upload and send to Kafka"""
	
	try:
		body = json.loads(event['body'])
		upload_data = body['uploadData']
		parts = body['parts']
		
		# Complete multipart upload
		complete_response = s3_client.complete_multipart_upload(
			Bucket=upload_data['bucket'],
			Key=upload_data['key'],
			UploadId=upload_data['uploadId'],
			MultipartUpload={'Parts': parts}
		)
		
		# Get file metadata
		head_response = s3_client.head_object(
			Bucket=upload_data['bucket'],
			Key=upload_data['key']
		)
		
		job_type = head_response['Metadata'].get('job-type', 'unknown')
		
		# Create job message
		kafka_message = {
			'job_id': str(uuid.uuid4()),
			'file_location': f"s3://{upload_data['bucket']}/{upload_data['key']}",
			'job_type': job_type,
			'file_size': head_response['ContentLength'],
			'upload_completed_at': datetime.utcnow().isoformat(),
			'original_name': head_response['Metadata'].get('original-name', ''),
			'processing_requirements': get_processing_requirements(job_type)
		}
		
		# Route to appropriate Kafka topic
		topic_mapping = {
			'gpu': 'model-training',
			'cpu': 'data-preprocessing',
			'memory': 'large-model-loading'
		}
		
		topic = topic_mapping.get(job_type, 'default-processing')
		message_id = str(uuid.uuid4())
		
		# In production, send to Kafka here
		# For now, log the message
		print(f"Would send to Kafka topic: {topic}")
		print(f"Message: {json.dumps(kafka_message)}")
		
		return {
			'statusCode': 200,
			'headers': {'Access-Control-Allow-Origin': '*'},
			'body': json.dumps({
				'messageId': message_id,
				'topic': topic,
				's3Location': f"s3://{upload_data['bucket']}/{upload_data['key']}"
			})
		}
	
	except Exception as e:
		print(f"Error: {str(e)}")
		
		# Send failure notification
		try:
			sns_client.publish(
				TopicArn=os.environ.get('SNS_TOPIC_ARN'),
				Message=f"Upload completion failed: {str(e)}",
				Subject="AI Model Upload Failed"
			)
		except:
			pass
		
		return {
			'statusCode': 500,
			'headers': {'Access-Control-Allow-Origin': '*'},
			'body': json.dumps({'error': str(e)})
		}

def get_processing_requirements(job_type):
	"""Get processing requirements for job type"""
	requirements = {
		'gpu': {
			'gpu_count': 1,
			'memory_gb': 16,
			'cpu_cores': 4,
			'estimated_time_minutes': 60
		},
		'cpu': {
			'gpu_count': 0,
			'memory_gb': 16,
			'cpu_cores': 8,
			'estimated_time_minutes': 30
		},
		'memory': {
			'gpu_count': 0,
			'memory_gb': 128,
			'cpu_cores': 16,
			'estimated_time_minutes': 45
		}
	}
	return requirements.get(job_type, requirements['cpu'])
