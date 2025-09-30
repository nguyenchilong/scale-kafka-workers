#!/usr/bin/env python3
"""Health check script for workers"""

import json
import time
import psutil
import os
import sys
from kafka import KafkaConsumer

def health_check():
	"""Perform health check"""
	health = {
		'status': 'healthy',
		'timestamp': int(time.time()),
		'worker_type': os.getenv('WORKER_TYPE'),
		'checks': {}
	}
	
	# System health
	health['checks']['cpu'] = psutil.cpu_percent(interval=1)
	health['checks']['memory'] = psutil.virtual_memory().percent
	health['checks']['disk'] = psutil.disk_usage('/').percent
	
	# Kafka connectivity
	try:
		consumer = KafkaConsumer(
			bootstrap_servers=os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092').split(','),
			consumer_timeout_ms=5000
		)
		consumer.close()
		health['checks']['kafka'] = 'connected'
	except:
		health['checks']['kafka'] = 'disconnected'
		health['status'] = 'unhealthy'
	
	return health

if __name__ == "__main__":
	result = health_check()
	print(json.dumps(result, indent=2))
	sys.exit(0 if result['status'] == 'healthy' else 1)
