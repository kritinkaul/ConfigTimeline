import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { format, parseISO } from 'date-fns';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Config {
  id: number;
  service_name: string;
  environment: string;
  config_key: string;
  config_value: string;
  version: number;
  created_at: string;
  created_by: string;
}

type ViewMode = 'current' | 'history' | 'point-in-time' | 'search';

function App() {
  const [services, setServices] = useState<string[]>([]);
  const [environments, setEnvironments] = useState<string[]>([]);
  const [selectedService, setSelectedService] = useState<string>('');
  const [selectedEnvironment, setSelectedEnvironment] = useState<string>('production');
  const [viewMode, setViewMode] = useState<ViewMode>('current');
  const [configs, setConfigs] = useState<Config[]>([]);
  const [history, setHistory] = useState<Config[]>([]);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [searchResults, setSearchResults] = useState<Config[]>([]);
  const [pointInTimeDate, setPointInTimeDate] = useState<string>('');
  const [pitConfigs, setPitConfigs] = useState<Config[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>('');

  // Fetch services on mount
  useEffect(() => {
    fetchServices();
    fetchEnvironments();
  }, []);

  // Fetch current config when service/environment changes
  useEffect(() => {
    if (selectedService && selectedEnvironment) {
      fetchCurrentConfig();
    }
  }, [selectedService, selectedEnvironment]);

  const fetchServices = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/services`);
      setServices(response.data.services);
      if (response.data.services.length > 0 && !selectedService) {
        setSelectedService(response.data.services[0]);
      }
    } catch (err) {
      setError('Failed to fetch services');
    }
  };

  const fetchEnvironments = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/environments`);
      setEnvironments(response.data.environments);
    } catch (err) {
      setError('Failed to fetch environments');
    }
  };

  const fetchCurrentConfig = async () => {
    if (!selectedService || !selectedEnvironment) return;
    
    setLoading(true);
    setError('');
    try {
      const response = await axios.get(
        `${API_BASE_URL}/configs/${selectedService}/${selectedEnvironment}`
      );
      setConfigs(response.data.configs);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch configuration');
      setConfigs([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    if (!selectedService || !selectedEnvironment) return;
    
    setLoading(true);
    setError('');
    try {
      const response = await axios.get(
        `${API_BASE_URL}/configs/${selectedService}/${selectedEnvironment}/history`
      );
      setHistory(response.data.history);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch history');
      setHistory([]);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    
    setLoading(true);
    setError('');
    try {
      const response = await axios.get(
        `${API_BASE_URL}/configs/search?q=${encodeURIComponent(searchQuery)}`
      );
      setSearchResults(response.data.results);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Search failed');
      setSearchResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handlePointInTimeQuery = async () => {
    if (!selectedService || !selectedEnvironment || !pointInTimeDate) return;
    
    setLoading(true);
    setError('');
    try {
      // Convert date to ISO format
      const timestamp = new Date(pointInTimeDate).toISOString();
      const response = await axios.get(
        `${API_BASE_URL}/configs/${selectedService}/${selectedEnvironment}/at/${timestamp}`
      );
      setPitConfigs(response.data.configs);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch point-in-time configuration');
      setPitConfigs([]);
    } finally {
      setLoading(false);
    }
  };

  const handleViewModeChange = (mode: ViewMode) => {
    setViewMode(mode);
    setError('');
    
    if (mode === 'history') {
      fetchHistory();
    } else if (mode === 'current') {
      fetchCurrentConfig();
    }
  };

  const formatTimestamp = (timestamp: string) => {
    try {
      return format(parseISO(timestamp), 'MMM dd, yyyy HH:mm:ss');
    } catch {
      return timestamp;
    }
  };

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <h1 className="text-2xl font-bold text-white">Config Manager</h1>
        <p className="text-gray-400 text-sm mt-1">Track configurations across environments</p>
      </header>

      <div className="flex h-[calc(100vh-88px)]">
        {/* Sidebar - Services List */}
        <div className="w-64 bg-gray-800 border-r border-gray-700 overflow-y-auto">
          <div className="p-4">
            <h2 className="text-sm font-semibold text-gray-400 uppercase mb-3">Services</h2>
            <div className="space-y-1">
              {services.map((service) => (
                <button
                  key={service}
                  onClick={() => setSelectedService(service)}
                  className={`w-full text-left px-3 py-2 rounded-lg transition-colors ${
                    selectedService === service
                      ? 'bg-blue-600 text-white'
                      : 'text-gray-300 hover:bg-gray-700'
                  }`}
                >
                  {service}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1 overflow-hidden flex flex-col">
          {/* Environment Tabs & View Mode */}
          <div className="bg-gray-800 border-b border-gray-700 px-6 py-3">
            <div className="flex items-center justify-between mb-3">
              <div className="flex space-x-2">
                {environments.map((env) => (
                  <button
                    key={env}
                    onClick={() => setSelectedEnvironment(env)}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      selectedEnvironment === env
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                    }`}
                  >
                    {env.charAt(0).toUpperCase() + env.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            {/* View Mode Tabs */}
            <div className="flex space-x-2">
              <button
                onClick={() => handleViewModeChange('current')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'current'
                    ? 'bg-gray-700 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                Current Config
              </button>
              <button
                onClick={() => handleViewModeChange('history')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'history'
                    ? 'bg-gray-700 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                History
              </button>
              <button
                onClick={() => handleViewModeChange('point-in-time')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'point-in-time'
                    ? 'bg-gray-700 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                Point-in-Time
              </button>
              <button
                onClick={() => handleViewModeChange('search')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'search'
                    ? 'bg-gray-700 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                Search
              </button>
            </div>
          </div>

          {/* Content Area */}
          <div className="flex-1 overflow-y-auto p-6">
            {error && (
              <div className="bg-red-900/50 border border-red-700 text-red-200 px-4 py-3 rounded-lg mb-4">
                {error}
              </div>
            )}

            {loading && (
              <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
              </div>
            )}

            {!loading && !error && (
              <>
                {/* Current Config View */}
                {viewMode === 'current' && (
                  <div>
                    <h2 className="text-xl font-semibold mb-4">
                      Current Configuration - {selectedService} ({selectedEnvironment})
                    </h2>
                    {configs.length === 0 ? (
                      <p className="text-gray-400">No configuration found</p>
                    ) : (
                      <div className="bg-gray-800 rounded-lg overflow-hidden">
                        <table className="w-full">
                          <thead className="bg-gray-700">
                            <tr>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Key</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Value</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Version</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Updated</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">By</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-gray-700">
                            {configs.map((config) => (
                              <tr key={config.id} className="hover:bg-gray-700/50">
                                <td className="px-6 py-4 text-sm font-mono text-blue-400">{config.config_key}</td>
                                <td className="px-6 py-4 text-sm font-mono text-green-400">{config.config_value}</td>
                                <td className="px-6 py-4 text-sm text-gray-300">v{config.version}</td>
                                <td className="px-6 py-4 text-sm text-gray-400">{formatTimestamp(config.created_at)}</td>
                                <td className="px-6 py-4 text-sm text-gray-400">{config.created_by}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                )}

                {/* History View */}
                {viewMode === 'history' && (
                  <div>
                    <h2 className="text-xl font-semibold mb-4">
                      Change History - {selectedService} ({selectedEnvironment})
                    </h2>
                    {history.length === 0 ? (
                      <p className="text-gray-400">No history found</p>
                    ) : (
                      <div className="space-y-4">
                        {history.map((config) => (
                          <div key={config.id} className="bg-gray-800 rounded-lg p-4 border-l-4 border-blue-600">
                            <div className="flex items-start justify-between">
                              <div className="flex-1">
                                <div className="flex items-center space-x-3 mb-2">
                                  <span className="font-mono text-blue-400 font-semibold">{config.config_key}</span>
                                  <span className="text-gray-500">→</span>
                                  <span className="font-mono text-green-400 font-semibold">{config.config_value}</span>
                                  <span className="text-xs bg-gray-700 px-2 py-1 rounded text-gray-300">v{config.version}</span>
                                </div>
                                <div className="flex items-center space-x-4 text-sm text-gray-400">
                                  <span>🕐 {formatTimestamp(config.created_at)}</span>
                                  <span>👤 {config.created_by}</span>
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Point-in-Time View */}
                {viewMode === 'point-in-time' && (
                  <div>
                    <h2 className="text-xl font-semibold mb-4">
                      Point-in-Time Query - {selectedService} ({selectedEnvironment})
                    </h2>
                    <div className="mb-6 bg-gray-800 p-4 rounded-lg">
                      <label className="block text-sm font-medium text-gray-300 mb-2">
                        Select Date & Time
                      </label>
                      <div className="flex space-x-3">
                        <input
                          type="datetime-local"
                          value={pointInTimeDate}
                          onChange={(e) => setPointInTimeDate(e.target.value)}
                          className="flex-1 bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <button
                          onClick={handlePointInTimeQuery}
                          disabled={!pointInTimeDate}
                          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white px-6 py-2 rounded-lg font-medium transition-colors"
                        >
                          Query
                        </button>
                      </div>
                    </div>

                    {pitConfigs.length > 0 && (
                      <div>
                        <h3 className="text-lg font-medium mb-3 text-gray-300">
                          Configuration at {formatTimestamp(pointInTimeDate)}
                        </h3>
                        <div className="bg-gray-800 rounded-lg overflow-hidden">
                          <table className="w-full">
                            <thead className="bg-gray-700">
                              <tr>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Key</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Value</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Version</th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase">Last Updated</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-700">
                              {pitConfigs.map((config) => (
                                <tr key={config.id} className="hover:bg-gray-700/50">
                                  <td className="px-6 py-4 text-sm font-mono text-blue-400">{config.config_key}</td>
                                  <td className="px-6 py-4 text-sm font-mono text-green-400">{config.config_value}</td>
                                  <td className="px-6 py-4 text-sm text-gray-300">v{config.version}</td>
                                  <td className="px-6 py-4 text-sm text-gray-400">{formatTimestamp(config.created_at)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Search View */}
                {viewMode === 'search' && (
                  <div>
                    <h2 className="text-xl font-semibold mb-4">Search Configurations</h2>
                    <div className="mb-6 bg-gray-800 p-4 rounded-lg">
                      <label className="block text-sm font-medium text-gray-300 mb-2">
                        Search across services, keys, and values
                      </label>
                      <div className="flex space-x-3">
                        <input
                          type="text"
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                          placeholder="e.g., pool_size, timeout, 100..."
                          className="flex-1 bg-gray-700 border border-gray-600 rounded-lg px-4 py-2 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <button
                          onClick={handleSearch}
                          disabled={!searchQuery.trim()}
                          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white px-6 py-2 rounded-lg font-medium transition-colors"
                        >
                          Search
                        </button>
                      </div>
                    </div>

                    {searchResults.length > 0 && (
                      <div>
                        <h3 className="text-lg font-medium mb-3 text-gray-300">
                          Found {searchResults.length} results for "{searchQuery}"
                        </h3>
                        <div className="space-y-3">
                          {searchResults.map((config) => (
                            <div key={config.id} className="bg-gray-800 rounded-lg p-4">
                              <div className="flex items-start justify-between mb-2">
                                <div className="flex items-center space-x-3">
                                  <span className="text-sm bg-gray-700 px-2 py-1 rounded text-gray-300">
                                    {config.service_name}
                                  </span>
                                  <span className="text-sm bg-gray-700 px-2 py-1 rounded text-gray-300">
                                    {config.environment}
                                  </span>
                                </div>
                                <span className="text-xs text-gray-400">{formatTimestamp(config.created_at)}</span>
                              </div>
                              <div className="flex items-center space-x-3">
                                <span className="font-mono text-blue-400">{config.config_key}</span>
                                <span className="text-gray-500">=</span>
                                <span className="font-mono text-green-400">{config.config_value}</span>
                                <span className="text-xs text-gray-500">v{config.version}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
