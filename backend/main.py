from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import os
from dotenv import load_dotenv

from services.worker_manager import WorkerManager
from services.job_router import JobRouter
from services.scaling_monitor import AutoScaler, ScalingAPI

load_dotenv()

app = FastAPI(
	title="AI Model Processing API",
	description="Auto-scaling Kafka worker system for AI model processing",
	version="1.0.0"
)

# CORS
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# Initialize services
worker_manager = WorkerManager()
job_router = JobRouter(os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092").split(","))
scaling_api = ScalingAPI()

# Pydantic Models
class JobSubmitRequest(BaseModel):
	job_id: str
	job_name: str
	file_location: str
	file_size: int
	file_type: Optional[str] = None
	metadata: Optional[Dict[str, Any]] = {}

class ScaleRequest(BaseModel):
	worker_type: str
	desired_capacity: int

class UploadInitRequest(BaseModel):
	fileName: str
	fileSize: int
	totalChunks: int
	jobType: str
	chunkSize: int = 10485760  # 10MB default

class UploadCompleteRequest(BaseModel):
	uploadData: Dict[str, str]
	parts: List[Dict[str, Any]]

# Health Check
@app.get("/health")
async def health_check():
	return {"status": "healthy", "service": "ai-model-processing"}

# Worker Management Endpoints
@app.get("/api/workers/status")
async def get_workers_status():
	"""Get status of all worker types"""
	try:
		status = scaling_api.get_worker_status()
		return {"success": True, "data": status}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/workers/scale")
async def scale_workers(request: ScaleRequest):
	"""Manually scale workers"""
	try:
		result = scaling_api.scale_workers(request.worker_type, request.desired_capacity)
		return result
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/workers/{worker_type}/history")
async def get_scaling_history(worker_type: str, limit: int = 50):
	"""Get scaling history for a worker type"""
	try:
		history = scaling_api.get_scaling_history(worker_type, limit)
		return {"success": True, "data": history}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

# Job Management Endpoints
@app.post("/api/jobs/submit")
async def submit_job(job: JobSubmitRequest, background_tasks: BackgroundTasks):
	"""Submit a job for processing"""
	try:
		job_data = job.dict()
		result = job_router.send_job(job_data)
		return result
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/jobs/topics/{worker_type}")
async def get_topics_for_worker(worker_type: str):
	"""Get Kafka topics for a worker type"""
	try:
		topics = job_router.get_topic_for_worker_type(worker_type)
		return {"success": True, "worker_type": worker_type, "topics": topics}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

# Upload Endpoints (proxy to Lambda)
@app.post("/api/upload/init")
async def init_upload(request: UploadInitRequest):
	"""Initialize multipart upload"""
	try:
		import boto3
		import json
		
		lambda_client = boto3.client('lambda')
		response = lambda_client.invoke(
			FunctionName='ai-model-processing-upload-init',
			Payload=json.dumps({'body': json.dumps(request.dict())})
		)
		
		result = json.loads(response['Payload'].read())
		return json.loads(result['body'])
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload/complete")
async def complete_upload(request: UploadCompleteRequest):
	"""Complete multipart upload"""
	try:
		import boto3
		import json
		
		lambda_client = boto3.client('lambda')
		response = lambda_client.invoke(
			FunctionName='ai-model-processing-upload-complete',
			Payload=json.dumps({'body': json.dumps(request.dict())})
		)
		
		result = json.loads(response['Payload'].read())
		return json.loads(result['body'])
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

# Kafka Metrics Endpoints
@app.get("/api/kafka/metrics")
async def get_kafka_metrics():
	"""Get Kafka queue metrics"""
	try:
		# This would get metrics from Kafka
		metrics = {
			"model-training": {"messages": 0, "lag": 0, "throughput": 0},
			"data-preprocessing": {"messages": 0, "lag": 0, "throughput": 0},
			"large-model-loading": {"messages": 0, "lag": 0, "throughput": 0}
		}
		return {"success": True, "data": metrics}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

# System Metrics Endpoints
@app.get("/api/metrics/system")
async def get_system_metrics():
	"""Get overall system metrics"""
	try:
		metrics = {
			"totalJobs": 0,
			"completedJobs": 0,
			"failedJobs": 0,
			"avgProcessingTime": 0,
			"totalDataProcessed": 0
		}
		return {"success": True, "data": metrics}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

# Alerts Endpoint
@app.get("/api/alerts")
async def get_alerts():
	"""Get active alerts"""
	try:
		alerts = []
		return {"success": True, "data": alerts}
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
	port = int(os.getenv("PORT", 8000))
	uvicorn.run(
		"main:app",
		host="0.0.0.0",
		port=port,
		reload=True,
		log_level="info"
	)
