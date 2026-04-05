import React, { useState, useEffect, useRef } from 'react';
import { Play, Square, Trash2, Server, Activity, Wifi, AlertCircle } from 'lucide-react';

const HttpServerPool = () => {
  const [serverStatus, setServerStatus] = useState('stopped');
  const [poolSize, setPoolSize] = useState(4);
  const [currentConnections, setCurrentConnections] = useState(0);
  const [secondaryServer, setSecondaryServer] = useState(false);
  const [logs, setLogs] = useState([]);
  const [requests, setRequests] = useState([]);
  const [stats, setStats] = useState({
    totalRequests: 0,
    getRequests: 0,
    postRequests: 0,
    putRequests: 0,
    deleteRequests: 0
  });

  const serverRef = useRef(null);
  const logEndRef = useRef(null);

  const mimeTypes = [
    { ext: 'html', type: 'text/html' },
    { ext: 'css', type: 'text/css' },
    { ext: 'js', type: 'application/javascript' },
    { ext: 'json', type: 'application/json' },
    { ext: 'jpg', type: 'image/jpeg' },
    { ext: 'png', type: 'image/png' },
    { ext: 'pdf', type: 'application/pdf' },
    { ext: 'txt', type: 'text/plain' }
  ];

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const addLog = (message, type = 'info') => {
    const timestamp = new Date().toLocaleTimeString();
    setLogs(prev => [...prev, { time: timestamp, message, type }]);
  };

  const simulateRequest = (method) => {
    if (serverStatus !== 'running') {
      addLog('Error: El servidor no está ejecutándose', 'error');
      return;
    }

    const newConn = currentConnections + 1;
    setCurrentConnections(newConn);
    
    const requestId = Date.now();
    const request = {
      id: requestId,
      method,
      path: method === 'GET' ? '/index.html' : '/api/data',
      status: 'processing'
    };
    
    setRequests(prev => [...prev, request]);
    addLog(`Nueva petición ${method} recibida (ID: ${requestId})`, 'success');

    // Actualizar estadísticas
    setStats(prev => ({
      ...prev,
      totalRequests: prev.totalRequests + 1,
      [`${method.toLowerCase()}Requests`]: prev[`${method.toLowerCase()}Requests`] + 1
    }));

    setTimeout(() => {
      if (newConn > poolSize) {
        addLog(`Pool lleno (${poolSize}/${poolSize}). Iniciando servidor secundario...`, 'warning');
        setSecondaryServer(true);
        
        setTimeout(() => {
          setRequests(prev => 
            prev.map(r => r.id === requestId ? {...r, status: 'completed', server: 'secondary'} : r)
          );
          addLog(`Petición ${requestId} completada por servidor secundario`, 'success');
          setCurrentConnections(prev => Math.max(0, prev - 1));
        }, 1500);
      } else {
        setRequests(prev => 
          prev.map(r => r.id === requestId ? {...r, status: 'completed', server: 'primary'} : r)
        );
        addLog(`Petición ${requestId} completada por servidor principal`, 'success');
        setCurrentConnections(prev => Math.max(0, prev - 1));
      }
    }, 2000);
  };

  const startServer = () => {
    setServerStatus('running');
    setLogs([]);
    setRequests([]);
    setStats({
      totalRequests: 0,
      getRequests: 0,
      postRequests: 0,
      putRequests: 0,
      deleteRequests: 0
    });
    addLog(`Servidor HTTP iniciado con pool de ${poolSize} conexiones`, 'success');
    addLog(`MIME types soportados: ${mimeTypes.length} tipos`, 'info');
  };

  const stopServer = () => {
    setServerStatus('stopped');
    setCurrentConnections(0);
    setSecondaryServer(false);
    setRequests([]);
    addLog('Servidor HTTP detenido', 'warning');
  };

  const clearLogs = () => {
    setLogs([]);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl shadow-2xl p-8 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2 flex items-center gap-3">
                <Server className="w-10 h-10" />
                Servidor HTTP con Pool de Conexiones
              </h1>
              <p className="text-blue-100">Simulación de servidor con gestión de conexiones y MIME types</p>
            </div>
            <div className="flex items-center gap-2">
              <div className={`w-4 h-4 rounded-full ${serverStatus === 'running' ? 'bg-green-400 animate-pulse' : 'bg-red-400'}`} />
              <span className="text-white font-semibold text-lg">
                {serverStatus === 'running' ? 'En línea' : 'Detenido'}
              </span>
            </div>
          </div>
        </div>

        {/* Control Panel */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          {/* Server Controls */}
          <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700">
            <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-blue-400" />
              Control del Servidor
            </h2>
            
            <div className="mb-4">
              <label className="block text-slate-300 text-sm font-medium mb-2">
                Tamaño del Pool de Conexiones
              </label>
              <input
                type="number"
                min="1"
                max="20"
                value={poolSize}
                onChange={(e) => setPoolSize(parseInt(e.target.value) || 1)}
                disabled={serverStatus === 'running'}
                className="w-full bg-slate-700 text-white rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
              />
            </div>

            <div className="flex gap-2">
              {serverStatus === 'stopped' ? (
                <button
                  onClick={startServer}
                  className="flex-1 bg-green-600 hover:bg-green-700 text-white font-semibold py-3 px-4 rounded-lg transition flex items-center justify-center gap-2"
                >
                  <Play className="w-5 h-5" />
                  Iniciar
                </button>
              ) : (
                <button
                  onClick={stopServer}
                  className="flex-1 bg-red-600 hover:bg-red-700 text-white font-semibold py-3 px-4 rounded-lg transition flex items-center justify-center gap-2"
                >
                  <Square className="w-5 h-5" />
                  Detener
                </button>
              )}
            </div>
          </div>

          {/* Server Status */}
          <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700">
            <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
              <Wifi className="w-5 h-5 text-purple-400" />
              Estado de Conexiones
            </h2>
            
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-slate-300">Conexiones actuales:</span>
                <span className="text-2xl font-bold text-white">{currentConnections}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-300">Capacidad del pool:</span>
                <span className="text-2xl font-bold text-blue-400">{poolSize}</span>
              </div>
              <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
                <div 
                  className={`h-full transition-all duration-300 ${
                    currentConnections > poolSize ? 'bg-red-500' : 'bg-green-500'
                  }`}
                  style={{ width: `${Math.min((currentConnections / poolSize) * 100, 100)}%` }}
                />
              </div>
              {secondaryServer && (
                <div className="bg-yellow-900/30 border border-yellow-600 rounded-lg p-2 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-yellow-400" />
                  <span className="text-yellow-400 text-sm">Servidor secundario activo</span>
                </div>
              )}
            </div>
          </div>

          {/* Statistics */}
          <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700">
            <h2 className="text-xl font-bold text-white mb-4">Estadísticas</h2>
            <div className="space-y-2">
              <div className="flex justify-between text-slate-300">
                <span>Total peticiones:</span>
                <span className="font-bold text-white">{stats.totalRequests}</span>
              </div>
              <div className="flex justify-between text-green-400">
                <span>GET:</span>
                <span className="font-bold">{stats.getRequests}</span>
              </div>
              <div className="flex justify-between text-blue-400">
                <span>POST:</span>
                <span className="font-bold">{stats.postRequests}</span>
              </div>
              <div className="flex justify-between text-yellow-400">
                <span>PUT:</span>
                <span className="font-bold">{stats.putRequests}</span>
              </div>
              <div className="flex justify-between text-red-400">
                <span>DELETE:</span>
                <span className="font-bold">{stats.deleteRequests}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Request Buttons */}
        <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700 mb-6">
          <h2 className="text-xl font-bold text-white mb-4">Simular Peticiones HTTP</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <button
              onClick={() => simulateRequest('GET')}
              disabled={serverStatus !== 'running'}
              className="bg-green-600 hover:bg-green-700 disabled:bg-slate-600 disabled:cursor-not-allowed text-white font-semibold py-3 px-4 rounded-lg transition"
            >
              GET
            </button>
            <button
              onClick={() => simulateRequest('POST')}
              disabled={serverStatus !== 'running'}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-slate-600 disabled:cursor-not-allowed text-white font-semibold py-3 px-4 rounded-lg transition"
            >
              POST
            </button>
            <button
              onClick={() => simulateRequest('PUT')}
              disabled={serverStatus !== 'running'}
              className="bg-yellow-600 hover:bg-yellow-700 disabled:bg-slate-600 disabled:cursor-not-allowed text-white font-semibold py-3 px-4 rounded-lg transition"
            >
              PUT
            </button>
            <button
              onClick={() => simulateRequest('DELETE')}
              disabled={serverStatus !== 'running'}
              className="bg-red-600 hover:bg-red-700 disabled:bg-slate-600 disabled:cursor-not-allowed text-white font-semibold py-3 px-4 rounded-lg transition"
            >
              DELETE
            </button>
          </div>
        </div>

        {/* Active Requests */}
        {requests.length > 0 && (
          <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700 mb-6">
            <h2 className="text-xl font-bold text-white mb-4">Peticiones Activas</h2>
            <div className="space-y-2 max-h-40 overflow-y-auto">
              {requests.slice(-10).reverse().map(req => (
                <div key={req.id} className="bg-slate-700 rounded-lg p-3 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className={`px-3 py-1 rounded-lg text-sm font-semibold ${
                      req.method === 'GET' ? 'bg-green-600' :
                      req.method === 'POST' ? 'bg-blue-600' :
                      req.method === 'PUT' ? 'bg-yellow-600' : 'bg-red-600'
                    } text-white`}>
                      {req.method}
                    </span>
                    <span className="text-slate-300">{req.path}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {req.server && (
                      <span className="text-xs text-slate-400">
                        {req.server === 'primary' ? 'Principal' : 'Secundario'}
                      </span>
                    )}
                    <span className={`px-2 py-1 rounded text-xs font-medium ${
                      req.status === 'processing' ? 'bg-yellow-900 text-yellow-300' :
                      'bg-green-900 text-green-300'
                    }`}>
                      {req.status === 'processing' ? 'Procesando...' : 'Completado'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Logs */}
        <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-white">Registro de Eventos</h2>
            <button
              onClick={clearLogs}
              className="text-slate-400 hover:text-white transition flex items-center gap-2"
            >
              <Trash2 className="w-4 h-4" />
              Limpiar
            </button>
          </div>
          <div className="bg-slate-900 rounded-lg p-4 h-64 overflow-y-auto font-mono text-sm">
            {logs.length === 0 ? (
              <div className="text-slate-500 text-center py-8">
                No hay eventos registrados. Inicia el servidor para comenzar.
              </div>
            ) : (
              logs.map((log, idx) => (
                <div key={idx} className="mb-2">
                  <span className="text-slate-500">[{log.time}]</span>{' '}
                  <span className={
                    log.type === 'error' ? 'text-red-400' :
                    log.type === 'success' ? 'text-green-400' :
                    log.type === 'warning' ? 'text-yellow-400' :
                    'text-blue-400'
                  }>
                    {log.message}
                  </span>
                </div>
              ))
            )}
            <div ref={logEndRef} />
          </div>
        </div>

        {/* MIME Types Info */}
        <div className="bg-slate-800 rounded-xl shadow-lg p-6 border border-slate-700 mt-6">
          <h2 className="text-xl font-bold text-white mb-4">MIME Types Soportados</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {mimeTypes.map((mime, idx) => (
              <div key={idx} className="bg-slate-700 rounded-lg p-3">
                <div className="text-blue-400 font-semibold">.{mime.ext}</div>
                <div className="text-slate-400 text-xs">{mime.type}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default HttpServerPool;