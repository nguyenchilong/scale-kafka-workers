import React, { useState, useEffect } from 'react';
import { Server, Activity, AlertTriangle, CheckCircle, Clock } from 'lucide-react';
import api from '../services/api';

const WorkerStatus = ({ workerType }) => {
	const [status, setStatus] = useState(null);
	const [loading, setLoading] = useState(true);
	const [error, setError] = useState(null);
	
	useEffect(() => {
		fetchWorkerStatus();
		const interval = setInterval(fetchWorkerStatus, 10000);
		return () => clearInterval(interval);
	}, [workerType]);
	
	const fetchWorkerStatus = async () => {
		try {
			setLoading(true);
			const response = await api.get('/workers/status');
			if (response.data.success) {
				setStatus(response.data.data[workerType]);
				setError(null);
			}
		} catch (err) {
			setError(err.message);
		} finally {
			setLoading(false);
		}
	};
	
	if (loading && !status) {
		return (
			<div className="bg-white rounded-lg shadow p-6">
				<div className="animate-pulse flex space-x-4">
					<div className="flex-1 space-y-4 py-1">
						<div className="h-4 bg-gray-200 rounded w-3/4"></div>
						<div className="space-y-2">
							<div className="h-4 bg-gray-200 rounded"></div>
							<div className="h-4 bg-gray-200 rounded w-5/6"></div>
						</div>
					</div>
				</div>
			</div>
		);
	}
	
	if (error) {
		return (
			<div className="bg-white rounded-lg shadow p-6">
				<div className="flex items-center text-red-600">
					<AlertTriangle className="h-5 w-5 mr-2" />
					<span>Error loading worker status: {error}</span>
				</div>
			</div>
		);
	}
	
	const getStatusColor = (utilization) => {
		if (utilization > 80) return 'text-red-600';
		if (utilization > 60) return 'text-yellow-600';
		return 'text-green-600';
	};
	
	const getStatusIcon = () => {
		if (status?.status === 'healthy') {
			return <CheckCircle className="h-5 w-5 text-green-500" />;
		}
		return <AlertTriangle className="h-5 w-5 text-yellow-500" />;
	};
	
	return (
		<div className="bg-white rounded-lg shadow p-6">
			<div className="flex items-center justify-between mb-4">
				<div className="flex items-center">
					<Server className="h-6 w-6 text-blue-500 mr-2" />
					<h3 className="text-lg font-semibold text-gray-900 capitalize">
						{workerType} Workers
					</h3>
				</div>
				{getStatusIcon()}
			</div>
			
			<div className="space-y-4">
				{/* Capacity Info */}
				<div className="grid grid-cols-2 gap-4">
					<div className="bg-gray-50 rounded-lg p-3">
						<p className="text-xs text-gray-500 mb-1">Current</p>
						<p className="text-2xl font-bold text-gray-900">
							{status?.current_capacity || 0}
						</p>
					</div>
					<div className="bg-gray-50 rounded-lg p-3">
						<p className="text-xs text-gray-500 mb-1">Desired</p>
						<p className="text-2xl font-bold text-gray-900">
							{status?.desired_capacity || 0}
						</p>
					</div>
				</div>
				
				{/* Utilization */}
				<div>
					<div className="flex justify-between items-center mb-2">
						<span className="text-sm text-gray-600">CPU Utilization</span>
						<span className={`text-sm font-medium ${getStatusColor(status?.cpu_utilization || 0)}`}>
              {(status?.cpu_utilization || 0).toFixed(1)}%
            </span>
					</div>
					<div className="w-full bg-gray-200 rounded-full h-2">
						<div
							className={`h-2 rounded-full transition-all ${
								(status?.cpu_utilization || 0) > 80
									? 'bg-red-500'
									: (status?.cpu_utilization || 0) > 60
										? 'bg-yellow-500'
										: 'bg-green-500'
							}`}
							style={{ width: `${status?.cpu_utilization || 0}%` }}
						/>
					</div>
				</div>
				
				{/* Instances List */}
				{status?.instances && status.instances.length > 0 && (
					<div className="border-t pt-4">
						<h4 className="text-sm font-medium text-gray-700 mb-2">Active Instances</h4>
						<div className="space-y-2">
							{status.instances.slice(0, 3).map((instance, idx) => (
								<div
									key={idx}
									className="flex items-center justify-between text-xs bg-gray-50 rounded p-2"
								>
									<span className="font-mono text-gray-600">{instance.id?.substring(0, 10)}...</span>
									<span className={`px-2 py-1 rounded ${
										instance.health === 'Healthy'
											? 'bg-green-100 text-green-800'
											: 'bg-yellow-100 text-yellow-800'
									}`}>
                    {instance.health}
                  </span>
								</div>
							))}
							{status.instances.length > 3 && (
								<p className="text-xs text-gray-500 text-center">
									+{status.instances.length - 3} more instances
								</p>
							)}
						</div>
					</div>
				)}
				
				{/* Last Updated */}
				<div className="flex items-center justify-between text-xs text-gray-500 border-t pt-3">
					<div className="flex items-center">
						<Clock className="h-3 w-3 mr-1" />
						<span>Last updated: {new Date().toLocaleTimeString()}</span>
					</div>
					<span className="capitalize">{status?.status || 'unknown'}</span>
				</div>
			</div>
		</div>
	);
};

export default WorkerStatus;
