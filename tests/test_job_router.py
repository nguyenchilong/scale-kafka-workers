import pytest
from backend.services.job_router import JobRouter

def test_file_extension_routing():
	"""Test routing based on file extensions"""
	router = JobRouter(['localhost:9092'])
	
	# PyTorch model should route to GPU
	job = router.analyze_job({
		'job_id': 'test-1',
		'job_name': 'test',
		'file_location': 's3://bucket/model.pt',
		'file_size': 1000000
	})
	assert job.requirements.worker_type == 'gpu'
	
	# CSV should route to CPU
	job = router.analyze_job({
		'job_id': 'test-2',
		'job_name': 'test',
		'file_location': 's3://bucket/data.csv',
		'file_size': 1000000
	})
	assert job.requirements.worker_type == 'cpu'

def test_job_name_pattern_routing():
	"""Test routing based on job name patterns"""
	router = JobRouter(['localhost:9092'])
	
	# Training job should route to GPU
	job = router.analyze_job({
		'job_id': 'test-3',
		'job_name': 'model_training_experiment',
		'file_location': 's3://bucket/file',
		'file_size': 1000000
	})
	assert job.requirements.worker_type == 'gpu'

def test_file_size_routing():
	"""Test routing based on file size"""
	router = JobRouter(['localhost:9092'])
	
	# Large file should route to memory workers
	job = router.analyze_job({
		'job_id': 'test-4',
		'job_name': 'test',
		'file_location': 's3://bucket/large.parquet',
		'file_size': 15 * 1024 * 1024 * 1024  # 15GB
	})
	assert job.requirements.worker_type == 'memory'
