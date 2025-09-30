#!/usr/bin/env python3
"""Test upload script for AI Model Processing System"""

import requests
import json
import os
import sys

API_URL = os.getenv('API_URL', 'http://localhost:8000')

def test_upload_init():
	"""Test upload initialization"""
	print("Testing upload initialization...")
	
	payload = {
		"fileName": "test_model.pt",
		"fileSize": 1073741824,  # 1GB
		"totalChunks": 100,
		"jobType": "gpu",
		"chunkSize": 10485760
	}
	
	response = requests.post(f"{API_URL}/api/upload/init", json=payload)
	
	if response.status_code == 200:
		print("Upload initialization successful")
		data = response.json()
		print(f"Upload ID: {data.get('uploadData', {}).get('uploadId')}")
		return data
	else:
		print(f"Upload initialization failed: {response.status_code}")
		print(response.text)
		return None

def test_job_submission():
	"""Test job submission"""
	print("\nTesting job submission...")
	
	payload = {
		"job_id": "test-job-001",
		"job_name": "test_pytorch_training",
		"file_location": "s3://test-bucket/test_model.pt",
		"file_size": 1073741824,
		"file_type": ".pt",
		"metadata": {
			"test": True,
			"model_type": "pytorch"
		}
	}
	
	response = requests.post(f"{API_URL}/api/jobs/submit", json=payload)
	
	if response.status_code == 200:
		print("Job submission successful")
		data = response.json()
		print(f"Job ID: {data.get('job_id')}")
		print(f"Worker Type: {data.get('worker_type')}")
		print(f"Topic: {data.get('topic')}")
		return data
	else:
		print(f"Job submission failed: {response.status_code}")
		print(response.text)
		return None

def test_worker_status():
	"""Test worker status endpoint"""
	print("\nTesting worker status...")
	
	response = requests.get(f"{API_URL}/api/workers/status")
	
	if response.status_code == 200:
		print("Worker status retrieved")
		data = response.json()
		
		if data.get('success'):
			for worker_type, status in data.get('data', {}).items():
				print(f"\n{worker_type.upper()} Workers:")
				print(f"  Current: {status.get('current_capacity', 0)}")
				print(f"  Desired: {status.get('desired_capacity', 0)}")
				print(f"  CPU Utilization: {status.get('cpu_utilization', 0):.1f}%")
		return data
	else:
		print(f"Worker status failed: {response.status_code}")
		return None

def test_health_check():
	"""Test health check endpoint"""
	print("\nTesting health check...")
	
	response = requests.get(f"{API_URL}/health")
	
	if response.status_code == 200:
		print("Health check passed")
		print(response.json())
		return True
	else:
		print(f"Health check failed: {response.status_code}")
		return False

def main():
	print("AI Model Processing System - Test Suite")
	print("=" * 50)
	
	# Check API availability
	if not test_health_check():
		print("\nAPI is not available. Exiting...")
		sys.exit(1)
	
	# Run tests
	test_worker_status()
	test_upload_init()
	test_job_submission()
	
	print("\n" + "=" * 50)
	print("All tests completed")

if __name__ == "__main__":
	main()
