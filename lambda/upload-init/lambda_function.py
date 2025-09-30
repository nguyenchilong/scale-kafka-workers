import json
import boto3
import uuid
import os

s3_client = boto3.client('s3')

def lambda_handler(event, context):
	"""Initialize multipart upload"""
	
	try:
		body = json.loads(event['body'])
		file_name = body['fileName']
		file_size = body['fileSize']
		total_chunks = body['totalChunks']
		job_type = body['jobType']
		chunk_size = body.get('chunkSize', 10 * 1024 * 1024)
		
		bucket_name = os.environ['S3_BUCKET']
		key = f"uploads/{job_type}/{uuid.uuid4()}-{file_name}"
		
		# Create multipart upload
		upload_response = s3_client.create_multipart_upload(
			Bucket=bucket_name,
			Key=key,
			Metadata={
				'job-type': job_type,
				'original-size': str(file_size),
				'original-name': file_name
			}
		)
		
		upload_id = upload_response['UploadId']
		
		# Generate presigned URLs
		presigned_urls = []
		for chunk_index in range(total_chunks):
			url = s3_client.generate_presigned_url(
				'upload_part',
				Params={
					'Bucket': bucket_name,
					'Key': key,
					'PartNumber': chunk_index + 1,
					'UploadId': upload_id
				},
				ExpiresIn=3600
			)
			presigned_urls.append(url)
		
		return {
			'statusCode': 200,
			'headers': {
				'Access-Control-Allow-Origin': '*',
				'Access-Control-Allow-Methods': 'POST, OPTIONS',
				'Access-Control-Allow-Headers': 'Content-Type'
			},
			'body': json.dumps({
				'uploadData': {
					'uploadId': upload_id,
					'bucket': bucket_name,
					'key': key
				},
				'presignedUrls': presigned_urls
			})
		}
	
	except Exception as e:
		print(f"Error: {str(e)}")
		return {
			'statusCode': 500,
			'headers': {'Access-Control-Allow-Origin': '*'},
			'body': json.dumps({'error': str(e)})
		}
