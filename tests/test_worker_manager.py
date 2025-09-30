import pytest
from backend.services.worker_manager import WorkerManager

@pytest.fixture
def worker_manager():
	return WorkerManager()

def test_get_worker_status(worker_manager):
	"""Test getting worker status"""
	status = worker_manager.get_worker_status()
	
	assert isinstance(status, dict)
	assert 'gpu' in status or 'cpu' in status or 'memory' in status

def test_kafka_bootstrap_servers(worker_manager):
	"""Test Kafka bootstrap servers retrieval"""
	servers = worker_manager.kafka_bootstrap_servers
	
	assert isinstance(servers, list)
	assert len(servers) > 0
