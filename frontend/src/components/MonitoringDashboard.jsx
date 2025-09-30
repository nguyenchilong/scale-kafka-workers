import React, { useState, useEffect } from 'react';
import { Activity, Server, Cpu, HardDrive, TrendingUp, TrendingDown, CheckCircle } from 'lucide-react';
import api from '../services/api';

const MonitoringDashboard = () => {
	const [workerStats, setWorkerStats] = useState({
		gpu: { current_capacity: 0, desired_capacity: 0, cpu_utilization: 0 },
		cpu: { current_capacity: 0, desired_capacity: 0, cpu_utilization: 0 },
		memory: { current_capacity: 0, desired_capacity: 0, cpu_utilization: 0 }
	});
	
	useEffect(() => {
		const fetchData = async () => {
			try {
				const response = await api.get('/workers/status');
				if (response.data.success) {
					setWorkerStats(response.data.data);
				}
			} catch (error) {
				console.error('Error fetching data:', error);
			}
		};
		
		fetchData();
		const interval = setInterval(fetchData, 10000);
		
		return () => clearInterval(interval);
	}, []);
	
	const scaleWorkers = async (workerType, desiredCapacity) => {
		try {
			await api.post('/workers/scale', {
				worker_type: workerType,
				desired_capacity: desiredCapacity
			});
			setTimeout(() => window.location.reload(), 2000);
		} catch (error) {
			console.error('Error scaling workers:', error);
		}
	};
	
	return (
		<div className="space-y-6">
			<h2 className="text-2xl font-bold text-gray-900">System Dashboard</h2>
			
			{/* System Overview */}
			<div className="grid grid-cols-1 md:grid-cols-4 gap-6">
				<div className="bg-white rounded-lg shadow p-6">
					<div className="flex items-center">
						<Activity className="h-8 w-8 text-blue-500" />
						<div className="ml-4">
							<p className="text-sm font-medium text-gray-600">Total Workers</p>
							<p className="text-2xl font-bold text-gray-900">
								{(workerStats.gpu?.current_capacity || 0) +
									(workerStats.cpu?.current_capacity || 0) +
									(workerStats.memory?.current_capacity || 0)}
							</p>
						</div>
					</div>
				</div>
				
				<div className="bg-white rounded-lg shadow p-6">
					<div className="flex items-center">
						<CheckCircle className="h-8 w-8 text-green-500" />
						<div className="ml-4">
							<p className="text-sm font-medium text-gray-600">Status</p>
							<p className="text-2xl font-bold text-green-600">Healthy</p>
						</div>
					</div>
				</div>
			</div>
			
			{/* Worker Groups */}
			<div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
				{Object.entries(workerStats).map(([workerType, stats]) => (
					<div key={workerType} className="bg-white rounded-lg shadow p-6">
						<div className="flex items-center justify-between mb-4">
							<h3 className="text-lg font-semibold text-gray-900 capitalize flex items-center">
								{workerType === 'gpu' && <Server className="h-5 w-5 text-yellow-500 mr-2" />}
								{workerType === 'cpu' && <Cpu className="h-5 w-5 text-blue-500 mr-2" />}
								{workerType === 'memory' && <HardDrive className="h-5 w-5 text-green-500 mr-2" />}
								{workerType.toUpperCase()} Workers
							</h3>
						</div>
						
						<div className="space-y-4">
							<div className="flex justify-between items-center">
								<span className="text-sm text-gray-600">Current / Desired</span>
								<span className="font-medium">
                  {stats.current_capacity || 0} / {stats.desired_capacity || 0}
                </span>
							</div>
							
							<div className="flex justify-between items-center">
								<span className="text-sm text-gray-600">CPU Utilization</span>
								<span className="font-medium">{stats.cpu_utilization || 0}%</span>
							</div>
							
							<div className="w-full bg-gray-200 rounded-full h-2">
								<div
									className={`h-2 rounded-full ${
										(stats.cpu_utilization || 0) > 80 ? 'bg-red-500' :
											(stats.cpu_utilization || 0) > 60 ? 'bg-yellow-500' : 'bg-green-500'
									}`}
									style={{ width: `${stats.cpu_utilization || 0}%` }}
								/>
							</div>
							
							<div className="flex space-x-2 pt-2">
								<button
									onClick={() => scaleWorkers(workerType, Math.max(1, (stats.desired_capacity || 1) - 1))}
									className="flex-1 bg-red-100 text-red-700 px-3 py-2 rounded-md text-sm font-medium hover:bg-red-200 flex items-center justify-center"
								>
									<TrendingDown className="h-4 w-4 mr-1" />
									Scale Down
								</button>
								<button
									onClick={() => scaleWorkers(workerType, (stats.desired_capacity || 0) + 1)}
									className="flex-1 bg-green-100 text-green-700 px-3 py-2 rounded-md text-sm font-medium hover:bg-green-200 flex items-center justify-center"
								>
									<TrendingUp className="h-4 w-4 mr-1" />
									Scale Up
								</button>
							</div>
						</div>
					</div>
				))}
			</div>
		</div>
	);
};

export default MonitoringDashboard;
