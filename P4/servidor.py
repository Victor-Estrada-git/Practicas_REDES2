from flask import Flask, render_template_string, jsonify
import threading
import time
from datetime import datetime

# Configuración de servidores
servidores = []
conexiones_activas = {}
logs = []
contador_peticiones = 0
lock = threading.Lock()

class Servidor:
    def __init__(self, id):
        self.id = id
        self.max_conexiones = 4
        self.conexiones = 0
        self.peticiones = []
        
    def agregar_conexion(self, peticion):
        with lock:
            self.conexiones += 1
            self.peticiones.append(peticion)
            
    def liberar_conexion(self, peticion_id):
        with lock:
            self.conexiones = max(0, self.conexiones - 1)
            self.peticiones = [p for p in self.peticiones if p['id'] != peticion_id]
    
    def tiene_espacio(self):
        return self.conexiones < self.max_conexiones
    
    def to_dict(self):
        return {
            'id': self.id,
            'conexiones': self.conexiones,
            'max_conexiones': self.max_conexiones,
            'peticiones': self.peticiones.copy()
        }

def agregar_log(mensaje, tipo='info'):
    timestamp = datetime.now().strftime("%H:%M:%S")
    logs.append({
        'timestamp': timestamp,
        'mensaje': mensaje,
        'tipo': tipo
    })
    if len(logs) > 20:
        logs.pop(0)
    print(f"[{timestamp}] {mensaje}")

# Inicializar con el primer servidor
servidores.append(Servidor(1))
agregar_log("🚀 Sistema iniciado - Servidor 1 activo", "success")

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Servidor HTTP con Pool de Conexiones</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            background: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header h1 {
            color: #667eea;
            margin-bottom: 10px;
        }
        .controls {
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .button-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 10px;
            margin-bottom: 16px;
        }
        .btn {
            padding: 15px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            font-size: 16px;
            color: white;
            transition: transform 0.1s;
        }
        .btn:hover {
            transform: scale(1.05);
        }
        .btn-get { background: #10b981; }
        .btn-post { background: #3b82f6; }
        .btn-put { background: #f59e0b; }
        .btn-delete { background: #ef4444; }
        .btn-reset { background: #6b7280; }
        .servidores {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 24px;
        }
        .servidor {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            border: 3px solid #10b981;
        }
        .servidor.lleno {
            border-color: #ef4444;
        }
        .servidor-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        .servidor-header h3 {
            color: #1f2937;
        }
        .badge-lleno {
            background: #fee2e2;
            color: #ef4444;
            padding: 4px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: bold;
        }
        .progress {
            margin-bottom: 16px;
        }
        .progress-info {
            display: flex;
            justify-content: space-between;
            margin-bottom: 8px;
            font-size: 14px;
        }
        .progress-bar-bg {
            height: 10px;
            background: #e5e7eb;
            border-radius: 5px;
            overflow: hidden;
        }
        .progress-bar {
            height: 100%;
            background: #10b981;
            transition: width 0.3s ease;
        }
        .progress-bar.lleno {
            background: #ef4444;
        }
        .peticiones {
            max-height: 200px;
            overflow-y: auto;
        }
        .peticion {
            background: #f9fafb;
            padding: 10px;
            border-radius: 6px;
            margin-bottom: 6px;
            font-size: 13px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .spinner {
            width: 14px;
            height: 14px;
            border: 2px solid #e5e7eb;
            border-top-color: #3b82f6;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        .logs {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .logs h2 {
            margin-bottom: 16px;
            color: #1f2937;
        }
        .log-container {
            background: #1f2937;
            color: #10b981;
            padding: 16px;
            border-radius: 8px;
            font-family: monospace;
            font-size: 13px;
            max-height: 300px;
            overflow-y: auto;
        }
        .log-entry {
            margin-bottom: 4px;
        }
        .log-success { color: #10b981; }
        .log-error { color: #ef4444; }
        .log-info { color: #60a5fa; }
        .stats {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
            margin-bottom: 24px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .stat-label {
            font-size: 12px;
            color: #6b7280;
            margin-bottom: 8px;
        }
        .stat-value {
            font-size: 32px;
            font-weight: bold;
            color: #667eea;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖥️ Servidor HTTP con Pool de Conexiones</h1>
            <p>Balanceo automático de carga - Máximo 4 conexiones por servidor</p>
        </div>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">Servidores Activos</div>
                <div class="stat-value" id="totalServidores">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total de Peticiones</div>
                <div class="stat-value" id="totalPeticiones">0</div>
            </div>
        </div>

        <div class="controls">
            <h2 style="margin-bottom: 16px;">Panel de Control</h2>
            <div class="button-grid">
                <button class="btn btn-get" onclick="enviarPeticion('GET')">GET</button>
                <button class="btn btn-post" onclick="enviarPeticion('POST')">POST</button>
                <button class="btn btn-put" onclick="enviarPeticion('PUT')">PUT</button>
                <button class="btn btn-delete" onclick="enviarPeticion('DELETE')">DELETE</button>
            </div>
            <button class="btn btn-reset" onclick="reiniciarSistema()" style="width: 100%;">🔄 Reiniciar Sistema</button>
        </div>

        <div class="servidores" id="servidores"></div>

        <div class="logs">
            <h2>📋 Logs del Sistema</h2>
            <div class="log-container" id="logs"></div>
        </div>
    </div>

    <script>
        function actualizarUI() {
            fetch('/estado')
                .then(res => res.json())
                .then(data => {
                    // Actualizar estadísticas
                    document.getElementById('totalServidores').textContent = data.servidores.length;
                    document.getElementById('totalPeticiones').textContent = data.total_peticiones;

                    // Actualizar servidores
                    const servidoresDiv = document.getElementById('servidores');
                    servidoresDiv.innerHTML = data.servidores.map(s => `
                        <div class="servidor ${s.conexiones === s.max_conexiones ? 'lleno' : ''}">
                            <div class="servidor-header">
                                <h3>🖥️ Servidor ${s.id}</h3>
                                ${s.conexiones === s.max_conexiones ? '<span class="badge-lleno">LLENO</span>' : ''}
                            </div>
                            <div class="progress">
                                <div class="progress-info">
                                    <span>Conexiones</span>
                                    <strong>${s.conexiones}/${s.max_conexiones}</strong>
                                </div>
                                <div class="progress-bar-bg">
                                    <div class="progress-bar ${s.conexiones === s.max_conexiones ? 'lleno' : ''}" 
                                         style="width: ${(s.conexiones / s.max_conexiones) * 100}%"></div>
                                </div>
                            </div>
                            <div>
                                <strong style="display: block; margin-bottom: 8px; color: #6b7280;">Peticiones Activas:</strong>
                                <div class="peticiones">
                                    ${s.peticiones.length === 0 ? 
                                        '<div style="text-align: center; color: #9ca3af; padding: 10px;">Sin peticiones activas</div>' :
                                        s.peticiones.map(p => `
                                            <div class="peticion">
                                                <div class="spinner"></div>
                                                <strong>${p.metodo}</strong>
                                                <span style="color: #6b7280;">/api/resource/${p.id}</span>
                                            </div>
                                        `).join('')
                                    }
                                </div>
                            </div>
                        </div>
                    `).join('');

                    // Actualizar logs
                    const logsDiv = document.getElementById('logs');
                    logsDiv.innerHTML = data.logs.length === 0 ? 
                        '<div class="log-entry log-info">Esperando peticiones...</div>' :
                        data.logs.map(l => `
                            <div class="log-entry log-${l.tipo}">
                                [${l.timestamp}] ${l.mensaje}
                            </div>
                        `).join('');
                    logsDiv.scrollTop = logsDiv.scrollHeight;
                });
        }

        function enviarPeticion(metodo) {
            fetch('/peticion', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ metodo: metodo })
            }).then(() => actualizarUI());
        }

        function reiniciarSistema() {
            fetch('/reiniciar', { method: 'POST' })
                .then(() => actualizarUI());
        }

        // Actualizar cada 500ms
        setInterval(actualizarUI, 500);
        actualizarUI();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/estado')
def obtener_estado():
    with lock:
        return jsonify({
            'servidores': [s.to_dict() for s in servidores],
            'logs': logs.copy(),
            'total_peticiones': contador_peticiones
        })

@app.route('/peticion', methods=['POST'])
def procesar_peticion():
    from flask import request
    global contador_peticiones
    
    metodo = request.json.get('metodo', 'GET')
    
    with lock:
        contador_peticiones += 1
        peticion_id = contador_peticiones
    
    # Buscar servidor disponible
    servidor_target = None
    for s in servidores:
        if s.tiene_espacio():
            servidor_target = s
            break
    
    # Si no hay espacio, crear nuevo servidor
    if servidor_target is None:
        nuevo_id = len(servidores) + 1
        servidor_target = Servidor(nuevo_id)
        servidores.append(servidor_target)
        agregar_log(f"🚀 SERVIDOR {nuevo_id} INICIADO - El pool del servidor anterior se llenó", "success")
    
    # Procesar petición en segundo plano
    def procesar():
        peticion = {
            'id': peticion_id,
            'metodo': metodo
        }
        
        servidor_target.agregar_conexion(peticion)
        agregar_log(f"📥 Servidor {servidor_target.id}: {metodo} /api/resource/{peticion_id} ({servidor_target.conexiones}/{servidor_target.max_conexiones} conexiones)", "info")
        
        time.sleep(2)  # Simular procesamiento
        
        servidor_target.liberar_conexion(peticion_id)
        agregar_log(f"✅ Servidor {servidor_target.id}: {metodo} completado ({servidor_target.conexiones}/{servidor_target.max_conexiones} conexiones)", "success")
    
    threading.Thread(target=procesar, daemon=True).start()
    
    return jsonify({'status': 'ok'})

@app.route('/reiniciar', methods=['POST'])
def reiniciar():
    global servidores, logs, contador_peticiones
    
    with lock:
        servidores.clear()
        logs.clear()
        contador_peticiones = 0
        servidores.append(Servidor(1))
        agregar_log("🔄 Sistema reiniciado - Servidor 1 activo", "success")
    
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 Servidor HTTP con Pool de Conexiones")
    print("=" * 60)
    print("\n📍 Abre tu navegador en: http://localhost:5000")
    print("\n⚙️  Configuración:")
    print("   - Máximo 4 conexiones por servidor")
    print("   - Balanceo automático de carga")
    print("\n🛑 Presiona Ctrl+C para detener el servidor\n")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)