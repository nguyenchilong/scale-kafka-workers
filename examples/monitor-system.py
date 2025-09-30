#!/usr/bin/env python3
"""System monitoring script"""

import requests
import time
import os
from datetime import datetime

API_URL = os.getenv('API_URL', 'http://localhost:8000')

def get_system_status():
	"""Get comprehensive system status"""
	try:
		# Worker status
		workers_response = requests.get(f"{API_URL}/api/workers/status")
		workers = workers_response.json()
		
		# Kafka metrics
		kafka_response = requests.get(f"{API_URL}/api/kafka/metrics")
		kafka = kafka_response.json()
		
		# System metrics
		system_response = requests.get(f"{API_URL}/api/metrics/system")
		system = system_response.json()
		
		return {
			'workers': workers.get('data', {}),
			'kafka': kafka.get('data', {}),
			'system': system.get('data', {})
		}
	except Exception as e:
		print(f"Error getting status: {e}")
		return None

def display_status(status):
	"""Display system status"""
	if not status:
		return
	
	print("\n" + "=" * 60)
	print(f"System Status - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
	print("=" * 60)
	
	# Workers
	print("\nWORKERS:")
	for worker_type, data in status['workers'].items():
		if 'error' in data:
			print(f"  {worker_type.upper()}: {data['error']}")
		else:
			print(f"  {worker_type.upper()}:")
			print(f"    Capacity: {data.get('current_capacity', 0)}/{data.get('desired_capacity', 0)}")
			print(f"    CPU: {data.get('cpu_utilization', 0):.1f}%")
			print(f"    Status: {data.get('status', 'unknown')}")
	
	# Kafka
	print("\nKAFKA:")
	for topic, data in status['kafka'].items():
		print(f"  {topic}:")
		print(f"    Messages: {data.get('messages', 0)}")
		print(f"    Lag: {data.get('lag', 0)}")
		print(f"    Throughput: {data.get('throughput', 0)} msg/s")
	
	# System
	print("\nSYSTEM:")
	sys_data = status['system']
	print(f"  Total Jobs: {sys_data.get('totalJobs', 0)}")
	print(f"  Completed: {sys_data.get('completedJobs', 0)}")
	print(f"  Failed: {sys_data.get('failedJobs', 0)}")
	print(f"  Avg Processing Time: {sys_data.get('avgProcessingTime', 0)} min")

def monitor_continuous(interval=10):
	"""Monitor system continuously"""
	print("Starting continuous monitoring (Ctrl+C to stop)...")
	print(f"Refresh interval: {interval} seconds")
	
	try:
		while True:
			status = get_system_status()
			display_status(status)
			time.sleep(interval)
	except KeyboardInterrupt:
		print("\n\nMonitoring stopped")

if __name__ == "__main__":
	import sys
	
	if len(sys.argv) > 1:
		interval = int(sys.argv[1])
	else:
		interval = 10
	
	monitor_continuous(interval)
