import React, { useState, useRef } from 'react';
import { Upload, Pause, Play, Square, CheckCircle, AlertCircle } from 'lucide-react';
import api from '../services/api';

const FileUploader = () => {
	const [uploads, setUploads] = useState([]);
	const [isUploading, setIsUploading] = useState(false);
	const fileInputRef = useRef();
	const uploadControllersRef = useRef({});
	
	const CHUNK_SIZE = 10 * 1024 * 1024; // 10MB
	
	const generateUploadId = () => Math.random().toString(36).substr(2, 9);
	
	const uploadFile = async (file, jobType) => {
		const uploadId = generateUploadId();
		const controller = new AbortController();
		uploadControllersRef.current[uploadId] = controller;
		
		const upload = {
			id: uploadId,
			name: file.name,
			size: file.size,
			jobType,
			status: 'uploading',
			progress: 0,
			uploadedChunks: 0,
			totalChunks: Math.ceil(file.size / CHUNK_SIZE),
			parts: [],
			startTime: Date.now()
		};
		
		setUploads(prev => [...prev, upload]);
		
		try {
			// Initialize upload
			const initResponse = await api.post('/upload/init', {
				fileName: file.name,
				fileSize: file.size,
				totalChunks: upload.totalChunks,
				jobType,
				chunkSize: CHUNK_SIZE
			});
			
			const { uploadData, presignedUrls } = initResponse.data;
			
			// Upload chunks
			for (let i = 0; i < upload.totalChunks; i++) {
				if (controller.signal.aborted) {
					throw new Error('Upload cancelled');
				}
				
				const start = i * CHUNK_SIZE;
				const end = Math.min(start + CHUNK_SIZE, file.size);
				const chunk = file.slice(start, end);
				
				const response = await fetch(presignedUrls[i], {
					method: 'PUT',
					body: chunk,
					signal: controller.signal
				});
				
				if (!response.ok) {
					throw new Error(`Chunk ${i} upload failed`);
				}
				
				const etag = response.headers.get('ETag');
				upload.parts.push({ PartNumber: i + 1, ETag: etag });
				
				setUploads(prev => prev.map(u =>
					u.id === uploadId
						? { ...u, uploadedChunks: i + 1, progress: ((i + 1) / u.totalChunks) * 100 }
						: u
				));
			}
			
			// Complete upload
			const completeResponse = await api.post('/upload/complete', {
				uploadData,
				parts: upload.parts
			});
			
			setUploads(prev => prev.map(u =>
				u.id === uploadId
					? { ...u, status: 'completed', kafkaMessageId: completeResponse.data.messageId }
					: u
			));
			
		} catch (error) {
			if (error.name === 'AbortError' || error.message === 'Upload cancelled') {
				setUploads(prev => prev.map(u =>
					u.id === uploadId ? { ...u, status: 'paused' } : u
				));
			} else {
				setUploads(prev => prev.map(u =>
					u.id === uploadId ? { ...u, status: 'error', error: error.message } : u
				));
			}
		} finally {
			delete uploadControllersRef.current[uploadId];
		}
	};
	
	const handleFileSelect = (event) => {
		const files = Array.from(event.target.files);
		const jobType = prompt("Enter job type (gpu/cpu/memory):", "gpu");
		
		if (!jobType) return;
		
		files.forEach(file => {
			if (file.size > 50 * 1024 * 1024 * 1024) {
				alert(`File ${file.name} is too large (max 50GB)`);
				return;
			}
			uploadFile(file, jobType);
		});
		
		event.target.value = '';
	};
	
	const pauseUpload = (uploadId) => {
		if (uploadControllersRef.current[uploadId]) {
			uploadControllersRef.current[uploadId].abort();
		}
	};
	
	const cancelUpload = (uploadId) => {
		if (uploadControllersRef.current[uploadId]) {
			uploadControllersRef.current[uploadId].abort();
		}
		setUploads(prev => prev.filter(u => u.id !== uploadId));
	};
	
	const formatFileSize = (bytes) => {
		if (bytes === 0) return '0 Bytes';
		const k = 1024;
		const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
	};
	
	const formatTime = (ms) => {
		const seconds = Math.floor(ms / 1000);
		const minutes = Math.floor(seconds / 60);
		const hours = Math.floor(minutes / 60);
		
		if (hours > 0) return `${hours}h ${minutes % 60}m`;
		if (minutes > 0) return `${minutes}m ${seconds % 60}s`;
		return `${seconds}s`;
	};
	
	return (
		<div className="bg-white rounded-lg shadow p-6">
			<h2 className="text-2xl font-bold mb-6 text-gray-800">
				Large File Uploader for AI Models
			</h2>
			
			{/* Upload Area */}
			<div
				className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center mb-6 hover:border-blue-400 transition-colors cursor-pointer"
				onClick={() => fileInputRef.current?.click()}
			>
				<Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />
				<p className="text-lg text-gray-600 mb-2">
					Click to upload or drag and drop
				</p>
				<p className="text-sm text-gray-500">
					Supports files up to 1TB • AI Models, Datasets, etc.
				</p>
				<input
					ref={fileInputRef}
					type="file"
					multiple
					className="hidden"
					onChange={handleFileSelect}
				/>
			</div>
			
			{/* Upload List */}
			<div className="space-y-4">
				{uploads.map(upload => (
					<div key={upload.id} className="border rounded-lg p-4 bg-gray-50">
						<div className="flex items-center justify-between mb-2">
							<div className="flex items-center space-x-2">
								{upload.status === 'completed' && <CheckCircle className="h-5 w-5 text-green-500" />}
								{upload.status === 'error' && <AlertCircle className="h-5 w-5 text-red-500" />}
								<h3 className="font-medium text-gray-800">{upload.name}</h3>
								<span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                  {upload.jobType}
                </span>
							</div>
							
							<div className="flex items-center space-x-2">
								{upload.status === 'uploading' && (
									<button
										onClick={() => pauseUpload(upload.id)}
										className="p-1 hover:bg-gray-200 rounded"
									>
										<Pause className="h-4 w-4" />
									</button>
								)}
								<button
									onClick={() => cancelUpload(upload.id)}
									className="p-1 hover:bg-gray-200 rounded text-red-500"
								>
									<Square className="h-4 w-4" />
								</button>
							</div>
						</div>
						
						<div className="flex items-center justify-between text-sm text-gray-600 mb-2">
							<span>{formatFileSize(upload.size)}</span>
							<span>{upload.progress.toFixed(1)}%</span>
						</div>
						
						<div className="w-full bg-gray-200 rounded-full h-2 mb-2">
							<div
								className={`h-2 rounded-full transition-all ${
									upload.status === 'completed' ? 'bg-green-500' :
										upload.status === 'error' ? 'bg-red-500' :
											upload.status === 'paused' ? 'bg-yellow-500' : 'bg-blue-500'
								}`}
								style={{ width: `${upload.progress}%` }}
							/>
						</div>
						
						<div className="flex justify-between text-xs text-gray-500">
							<span>{upload.uploadedChunks} / {upload.totalChunks} chunks</span>
							<span>
                {upload.status === 'uploading' && `Elapsed: ${formatTime(Date.now() - upload.startTime)}`}
								{upload.status === 'completed' && 'Upload completed'}
								{upload.status === 'error' && `Error: ${upload.error}`}
								{upload.status === 'paused' && 'Upload paused'}
              </span>
						</div>
						
						{upload.kafkaMessageId && (
							<div className="mt-2 text-xs text-green-600">
								Kafka Message ID: {upload.kafkaMessageId}
							</div>
						)}
					</div>
				))}
			</div>
			
			{uploads.length === 0 && (
				<div className="text-center text-gray-500 py-8">
					No uploads yet. Select files to get started.
				</div>
			)}
		</div>
	);
};

export default FileUploader;
