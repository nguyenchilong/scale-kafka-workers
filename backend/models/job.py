from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
	"""Job status enumeration"""
	PENDING = "pending"
	QUEUED = "queued"
	PROCESSING = "processing"
	COMPLETED = "completed"
	FAILED = "failed"
	CANCELLED = "cancelled"


class JobRequirements(BaseModel):
	"""Job processing requirements"""
	worker_type: str = Field(..., description="Required worker type (gpu/cpu/memory)")
	min_cpu: int = Field(default=1, description="Minimum CPU cores required")
	min_memory_gb: int = Field(default=8, description="Minimum memory in GB")
	min_gpu: int = Field(default=0, description="Minimum GPU count")
	estimated_time_minutes: int = Field(default=30, description="Estimated processing time")
	priority: str = Field(default="medium", description="Job priority (low/medium/high)")


class Job(BaseModel):
	"""Job data model"""
	job_id: str = Field(..., description="Unique job identifier")
	job_name: str = Field(..., description="Job name")
	file_location: str = Field(..., description="S3 file location")
	file_size: int = Field(..., description="File size in bytes")
	file_type: Optional[str] = Field(None, description="File extension")
	
	status: JobStatus = Field(default=JobStatus.PENDING, description="Current job status")
	requirements: Optional[JobRequirements] = Field(None, description="Job requirements")
	
	created_at: datetime = Field(default_factory=datetime.utcnow)
	started_at: Optional[datetime] = None
	completed_at: Optional[datetime] = None
	
	worker_id: Optional[str] = Field(None, description="Assigned worker ID")
	error_message: Optional[str] = Field(None, description="Error message if failed")
	
	metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
	
	class Config:
		json_encoders = {
			datetime: lambda v: v.isoformat()
		}


class JobSubmission(BaseModel):
	"""Job submission request"""
	job_name: str
	file_location: str
	file_size: int
	file_type: Optional[str] = None
	metadata: Optional[Dict[str, Any]] = {}


class JobResponse(BaseModel):
	"""Job submission response"""
	success: bool
	job_id: str
	topic: Optional[str] = None
	partition: Optional[int] = None
	worker_type: Optional[str] = None
	message: Optional[str] = None
