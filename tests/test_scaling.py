import pytest
from backend.services.scaling_monitor import AutoScaler, ScalingMetrics

@pytest.fixture
def autoscaler():
	return AutoScaler()

def test_scaling_config(autoscaler):
	"""Test scaling configuration"""
	assert 'gpu' in autoscaler.scaling_config
	assert 'cpu' in autoscaler.scaling_config
	assert 'memory' in autoscaler.scaling_config
	
	gpu_config = autoscaler.scaling_config['gpu']
	assert gpu_config['min_capacity'] >= 1
	assert gpu_config['max_capacity'] > gpu_config['min_capacity']

def test_scaling_signals(autoscaler):
	"""Test scaling signal calculation"""
	metrics = ScalingMetrics(
		worker_type='gpu',
		current_capacity=5,
		desired_capacity=5,
		max_capacity=50,
		min_capacity=1,
		cpu_utilization=85.0,
		memory_utilization=70.0,
		queue_length=25,
		average_processing_time=45.0
	)
	
	signals = autoscaler._calculate_scaling_signals(metrics, autoscaler.scaling_config['gpu'])
	
	assert signals['scale_up_score'] > 0
	assert len(signals['reasons']) > 0
