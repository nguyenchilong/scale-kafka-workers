import json
import boto3
import os
from datetime import datetime

sns_client = boto3.client('sns')
ses_client = boto3.client('ses')

def lambda_handler(event, context):
	"""Send notifications for job failures and system alerts"""
	
	try:
		# Parse event
		if 'Records' in event:
			# SNS event
			for record in event['Records']:
				message = json.loads(record['Sns']['Message'])
				send_notification(message)
		else:
			# Direct invocation
			send_notification(event)
		
		return {
			'statusCode': 200,
			'body': json.dumps({'message': 'Notification sent successfully'})
		}
	
	except Exception as e:
		print(f"Error: {str(e)}")
		return {
			'statusCode': 500,
			'body': json.dumps({'error': str(e)})
		}

def send_notification(message):
	"""Send notification via SNS and/or email"""
	
	notification_type = message.get('type', 'info')
	subject = message.get('subject', 'AI Model Processing Notification')
	body = message.get('message', '')
	
	# Format message
	formatted_message = format_message(notification_type, subject, body, message)
	
	# Send SNS notification
	if os.environ.get('SNS_TOPIC_ARN'):
		send_sns(formatted_message, subject)
	
	# Send email for critical alerts
	if notification_type == 'critical' and os.environ.get('ALERT_EMAIL'):
		send_email(formatted_message, subject)
	
	# Send Slack notification
	if os.environ.get('SLACK_WEBHOOK_URL'):
		send_slack(formatted_message, notification_type)

def format_message(notification_type, subject, body, details):
	"""Format notification message"""
	
	emoji = {
		'success': '✅',
		'warning': '⚠️',
		'error': '❌',
		'critical': '🚨',
		'info': 'ℹ️'
	}.get(notification_type, 'ℹ️')
	
	message = f"{emoji} {subject}\n\n"
	message += f"{body}\n\n"
	
	if details.get('job_id'):
		message += f"Job ID: {details['job_id']}\n"
	if details.get('worker_id'):
		message += f"Worker ID: {details['worker_id']}\n"
	if details.get('error'):
		message += f"Error: {details['error']}\n"
	
	message += f"\nTimestamp: {datetime.utcnow().isoformat()}Z"
	
	return message

def send_sns(message, subject):
	"""Send SNS notification"""
	try:
		sns_client.publish(
			TopicArn=os.environ['SNS_TOPIC_ARN'],
			Subject=subject,
			Message=message
		)
		print(f"SNS notification sent: {subject}")
	except Exception as e:
		print(f"Error sending SNS: {e}")

def send_email(message, subject):
	"""Send email via SES"""
	try:
		ses_client.send_email(
			Source=os.environ.get('FROM_EMAIL', 'noreply@example.com'),
			Destination={'ToAddresses': [os.environ['ALERT_EMAIL']]},
			Message={
				'Subject': {'Data': subject},
				'Body': {'Text': {'Data': message}}
			}
		)
		print(f"Email sent: {subject}")
	except Exception as e:
		print(f"Error sending email: {e}")

def send_slack(message, notification_type):
	"""Send Slack notification"""
	try:
		import requests
		
		color = {
			'success': 'good',
			'warning': 'warning',
			'error': 'danger',
			'critical': 'danger',
			'info': '#439FE0'
		}.get(notification_type, '#439FE0')
		
		payload = {
			'attachments': [{
				'color': color,
				'text': message,
				'footer': 'AI Model Processing System',
				'ts': int(datetime.utcnow().timestamp())
			}]
		}
		
		requests.post(os.environ['SLACK_WEBHOOK_URL'], json=payload)
		print("Slack notification sent")
	except Exception as e:
		print(f"Error sending Slack: {e}")
