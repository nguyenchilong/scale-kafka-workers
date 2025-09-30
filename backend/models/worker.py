from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field


class WorkerType(str, Enum):
	"""Worker type enumeration"""
	GPU = "gpu"
	CPU = "cpu"
	MEMORY = "memory"


class WorkerStatus(str, Enum):
	"""Worker status enumeration"""
	HEALTHY = "healthy"
	UNHEALTHY = "unhealthy"
	STARTING = "starting"
	STOPPING = "stopping"
	TERMINATED = "terminated"


class WorkerCapabilities(BaseModel):
	"""Worker capabilities"""
	cpu_cores: int
	memory_gb: int
	gpu_count: int = 0
	can_train_models: bool = False
	can_process_large_data: bool = False
	parallel_processing: bool = True


class Worker(BaseModel):
	"""Worker data model"""
	worker_id: str = Field(..., description="Unique worker identifier")
	worker_type: WorkerType = Field(..., description="Worker type")
	instance_id: str = Field(..., description="EC2 instance ID")
	
	status: WorkerStatus = Field(default=WorkerStatus.STARTING)
	capabilities: WorkerCapabilities
	
	kafka_topics: List[str] = Field(default_factory=list)
	consumer_group: str
	
	current_job_id: Optional[str] = None
	jobs_processed: int = 0
	jobs_failed: int = 0
	
	created_at: datetime = Field(default_factory=datetime.utcnow)
	last_heartbeat: Optional[datetime] = None
	
	cpu_utilization: float = 0.0
	memory_utilization: float = 0.0
	gpu_utilization: float = 0.0
	
	metadata: Dict = Field(default_factory=dict)
	
	class Config:
		json_encoders = {
			datetime: lambda v: v.isoformat()
		}


class WorkerMetrics(BaseModel):
	"""Worker metrics"""
	worker_id: str
	cpu_utilization: float
	memory_utilization: float
	gpu_utilization: float = 0.0
	disk_utilization: float = 0.0
	network_in_bytes: int = 0
	network_out_bytes: int = 0
	timestamp: datetime = Field(default_factory=datetime.utcnow)


class WorkerScaleRequest(BaseModel):
	"""Worker scaling request"""
	worker_type: WorkerType
	desired_capacity: int = Field(..., ge=0, description="Desired number of workers")


class WorkerStatusResponse(BaseModel):
	"""Worker status response"""
	worker_type: str
	current_capacity: int
	desired_capacity: int
	min_capacity: int
	max_capacity: int
	healthy_instances: int
	cpu_utilization: float
	status: str
