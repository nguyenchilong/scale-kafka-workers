import React, { useState } from 'react';
import FileUploader from './components/FileUploader';
import MonitoringDashboard from './components/MonitoringDashboard';

function App() {
	const [activeTab, setActiveTab] = useState('upload');
	
	return (
		<div className="min-h-screen bg-gray-100">
			<nav className="bg-white shadow-sm">
				<div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
					<div className="flex justify-between h-16">
						<div className="flex">
							<div className="flex-shrink-0 flex items-center">
								<h1 className="text-2xl font-bold text-gray-900">
									AI Model Processing
								</h1>
							</div>
							<div className="hidden sm:ml-6 sm:flex sm:space-x-8">
								<button
									onClick={() => setActiveTab('upload')}
									className={`${
										activeTab === 'upload'
											? 'border-blue-500 text-gray-900'
											: 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
									} inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium`}
								>
									Upload
								</button>
								<button
									onClick={() => setActiveTab('monitoring')}
									className={`${
										activeTab === 'monitoring'
											? 'border-blue-500 text-gray-900'
											: 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
									} inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium`}
								>
									Monitoring
								</button>
							</div>
						</div>
					</div>
				</div>
			</nav>
			
			<main className="py-10">
				<div className="max-w-7xl mx-auto sm:px-6 lg:px-8">
					{activeTab === 'upload' ? <FileUploader /> : <MonitoringDashboard />}
				</div>
			</main>
		</div>
	);
}

export default App;
