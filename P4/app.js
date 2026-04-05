import React, { useState, useEffect } from 'react';
import { Server, Users, Activity, AlertCircle, CheckCircle } from 'lucide-react';

function App() {
  const [servers, setServers] = useState([
    { id: 1, active: true, connections: 0, maxConnections: 4, requests: [] }
  ]);
  const [totalRequests, setTotalRequests] = useState(0);
  const [logs, setLogs] = useState([]);

  const addLog = (message, type = 'info') => {
    const timestamp = new Date().toLocaleTimeString();
    setLogs(prev => [...prev, { message, type, timestamp }].slice(-10));
  };

  const handleRequest = async (method) => {
    setTotalRequests(prev => prev + 1);
    const requestId = totalRequests + 1;

    // Buscar servidor disponible
    let targetServer = servers.find(s => s.active && s.connections < s.maxConnections);
    
    if (!targetServer) {
      // Crear nuevo servidor
      const newServerId = servers.length + 1;
      const newServer = {
        id: newServerId,
        active: true,
        connections: 0,
        maxConnections: 4,
        requests: []
      };
      
      setServers(prev => [...prev, newServer]);
      addLog(`🚀 SERVIDOR ${newServerId} INICIADO - El pool del servidor anterior se llenó`, 'success');
      targetServer = newServer;
    }

    const serverId = targetServer.id;
    
    // Agregar conexión
    setServers(prev => prev.map(s => {
      if (s.id === serverId) {
        return {
          ...s,
          connections: s.connections + 1,
          requests: [...s.requests, { id: requestId, method, status: 'processing' }]
        };
      }
      return s;
    }));

    addLog(`📥 Servidor ${serverId}: ${method} /api/resource/${requestId} (${targetServer.connections + 1}/${targetServer.maxConnections} conexiones)`, 'info');

    // Simular procesamiento de petición
    await new Promise(resolve => setTimeout(resolve, 2000));

    // Liberar conexión
    setServers(prev => prev.map(s => {
      if (s.id === serverId) {
        return {
          ...s,
          connections: Math.max(0, s.connections - 1),
          requests: s.requests.map(r => 
            r.id === requestId ? { ...r, status: 'completed' } : r
          )
        };
      }
      return s;
    }));

    addLog(`✅ Servidor ${serverId}: ${method} completado (${Math.max(0, targetServer.connections)}/${targetServer.maxConnections} conexiones)`, 'success');
  };

  const resetServers = () => {
    setServers([
      { id: 1, active: true, connections: 0, maxConnections: 4, requests: [] }
    ]);
    setTotalRequests(0);
    setLogs([]);
    addLog('🔄 Sistema reiniciado', 'info');
  };

  const methods = ['GET', 'POST', 'PUT', 'DELETE'];

  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      <div style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', padding: '30px', borderRadius: '12px', marginBottom: '24px', color: 'white' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
          <Server size={32} />
          <h1 style={{ margin: 0, fontSize: '28px' }}>Servidor HTTP con Pool de Conexiones</h1>
        </div>
        <p style={{ margin: 0, opacity: 0.9 }}>
          Balanceo automático de carga - Máximo 4 conexiones por servidor
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '24px' }}>
        <div style={{ background: 'white', padding: '20px', borderRadius: '12px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
          <h2 style={{ margin: '0 0 16px 0', fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Activity size={20} />
            Panel de Control
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '16px' }}>
            {methods.map(method => (
              <button
                key={method}
                onClick={() => handleRequest(method)}
                style={{
                  padding: '12px',
                  background: method === 'GET' ? '#10b981' : method === 'POST' ? '#3b82f6' : method === 'PUT' ? '#f59e0b' : '#ef4444',
                  color: 'white',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontWeight: '600',
                  fontSize: '14px',
                  transition: 'transform 0.1s'
                }}
                onMouseOver={(e) => e.target.style.transform = 'scale(1.05)'}
                onMouseOut={(e) => e.target.style.transform = 'scale(1)'}
              >
                {method}
              </button>
            ))}
          </div>
          <button
            onClick={resetServers}
            style={{
              width: '100%',
              padding: '12px',
              background: '#6b7280',
              color: 'white',
              border: 'none',
              borderRadius: '8px',
              cursor: 'pointer',
              fontWeight: '600',
              fontSize: '14px'
            }}
          >
            🔄 Reiniciar Sistema
          </button>
        </div>

        <div style={{ background: 'white', padding: '20px', borderRadius: '12px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
          <h2 style={{ margin: '0 0 16px 0', fontSize: '18px' }}>Estadísticas</h2>
          <div style={{ display: 'grid', gap: '12px' }}>
            <div style={{ padding: '12px', background: '#f3f4f6', borderRadius: '8px' }}>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '4px' }}>Servidores Activos</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#667eea' }}>{servers.length}</div>
            </div>
            <div style={{ padding: '12px', background: '#f3f4f6', borderRadius: '8px' }}>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '4px' }}>Total de Peticiones</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981' }}>{totalRequests}</div>
            </div>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '20px', marginBottom: '24px' }}>
        {servers.map(server => (
          <div
            key={server.id}
            style={{
              background: 'white',
              padding: '20px',
              borderRadius: '12px',
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
              border: `2px solid ${server.connections === server.maxConnections ? '#ef4444' : '#10b981'}`
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Server size={20} color={server.connections === server.maxConnections ? '#ef4444' : '#10b981'} />
                Servidor {server.id}
              </h3>
              {server.connections === server.maxConnections && (
                <span style={{ background: '#fee2e2', color: '#ef4444', padding: '4px 8px', borderRadius: '6px', fontSize: '12px', fontWeight: '600' }}>
                  LLENO
                </span>
              )}
            </div>
            
            <div style={{ marginBottom: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '14px' }}>
                <span>Conexiones</span>
                <span style={{ fontWeight: 'bold' }}>{server.connections}/{server.maxConnections}</span>
              </div>
              <div style={{ height: '8px', background: '#e5e7eb', borderRadius: '4px', overflow: 'hidden' }}>
                <div
                  style={{
                    height: '100%',
                    width: `${(server.connections / server.maxConnections) * 100}%`,
                    background: server.connections === server.maxConnections ? '#ef4444' : '#10b981',
                    transition: 'width 0.3s ease'
                  }}
                />
              </div>
            </div>

            <div>
              <div style={{ fontSize: '14px', fontWeight: '600', marginBottom: '8px', color: '#6b7280' }}>
                Peticiones Activas:
              </div>
              <div style={{ maxHeight: '150px', overflowY: 'auto' }}>
                {server.requests.filter(r => r.status === 'processing').length === 0 ? (
                  <div style={{ padding: '8px', textAlign: 'center', color: '#9ca3af', fontSize: '12px' }}>
                    Sin peticiones activas
                  </div>
                ) : (
                  server.requests.filter(r => r.status === 'processing').map(req => (
                    <div
                      key={req.id}
                      style={{
                        padding: '8px',
                        background: '#f9fafb',
                        borderRadius: '6px',
                        marginBottom: '4px',
                        fontSize: '12px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px'
                      }}
                    >
                      <Activity size={14} style={{ animation: 'spin 1s linear infinite' }} />
                      <span style={{ fontWeight: '600' }}>{req.method}</span>
                      <span style={{ color: '#6b7280' }}>/api/resource/{req.id}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      <div style={{ background: 'white', padding: '20px', borderRadius: '12px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <h2 style={{ margin: '0 0 16px 0', fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertCircle size={20} />
          Logs del Sistema
        </h2>
        <div style={{ 
          background: '#1f2937', 
          color: '#10b981', 
          padding: '16px', 
          borderRadius: '8px', 
          fontFamily: 'monospace', 
          fontSize: '13px',
          maxHeight: '300px',
          overflowY: 'auto'
        }}>
          {logs.length === 0 ? (
            <div style={{ color: '#6b7280' }}>Esperando peticiones...</div>
          ) : (
            logs.map((log, idx) => (
              <div key={idx} style={{ marginBottom: '4px', color: log.type === 'success' ? '#10b981' : log.type === 'error' ? '#ef4444' : '#60a5fa' }}>
                [{log.timestamp}] {log.message}
              </div>
            ))
          )}
        </div>
      </div>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}

export default App;