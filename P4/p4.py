from flask import Flask, render_template_string, jsonify, request
import threading
import time
from datetime import datetime

# Configuración global
servidores = {}
logs = []
contador_peticiones = 0
lock = threading.Lock()
tamano_pool_global = 4
servidores_iniciados = set()

class Servidor:
    def __init__(self, id, puerto, tamano_pool):
        self.id = id
        self.puerto = puerto
        self.max_conexiones = tamano_pool
        self.conexiones = 0
        self.peticiones = []
        self.app = None
        self.servidor_siguiente_creado = False
        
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
    
    def debe_redirigir(self):
        # Redirigir cuando se llena la mitad del pool
        return self.conexiones >= (self.max_conexiones / 2)
    
    def to_dict(self):
        return {
            'id': self.id,
            'puerto': self.puerto,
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
    if len(logs) > 30:
        logs.pop(0)
    print(f"[{timestamp}] {mensaje}")

def crear_app_servidor(servidor_id, puerto, tamano_pool):
    app = Flask(f"servidor_{servidor_id}")
    
    # Crear el servidor y registrarlo
    servidor = Servidor(servidor_id, puerto, tamano_pool)
    servidores[servidor_id] = servidor

    HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Servidor {{ servidor_id }} - Pool de Conexiones</title>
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
        .server-badge {
            background: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 8px 16px rgba(0,0,0,0.2);
            text-align: center;
            border: 4px solid #667eea;
        }
        .server-badge h1 {
            color: #667eea;
            font-size: 42px;
            margin-bottom: 12px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        }
        .server-badge p {
            color: #6b7280;
            font-size: 18px;
            font-weight: 600;
        }
        .server-info {
            background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
            border: 4px solid #f59e0b;
            padding: 25px;
            border-radius: 12px;
            margin-bottom: 24px;
            text-align: center;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        .server-info h2 {
            color: #92400e;
            margin-bottom: 10px;
            font-size: 24px;
        }
        .server-info p {
            color: #78350f;
            font-size: 16px;
        }
        .controls {
            background: white;
            padding: 25px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .pool-config {
            background: #eff6ff;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            border: 2px solid #3b82f6;
        }
        .pool-config h3 {
            color: #1e40af;
            margin-bottom: 12px;
        }
        .pool-input-group {
            display: flex;
            gap: 10px;
            align-items: center;
        }
        .pool-input {
            flex: 1;
            padding: 12px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
        }
        .pool-btn {
            padding: 12px 24px;
            background: #3b82f6;
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            font-size: 14px;
        }
        .pool-btn:hover {
            background: #2563eb;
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
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 24px;
        }
        .status-card {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            text-align: center;
        }
        .status-label {
            font-size: 14px;
            color: #6b7280;
            margin-bottom: 10px;
            font-weight: 600;
        }
        .status-value {
            font-size: 48px;
            font-weight: bold;
            color: #667eea;
        }
        .servidor {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            border: 3px solid #10b981;
            margin-bottom: 24px;
        }
        .servidor.medio-lleno {
            border-color: #f59e0b;
            background: #fffbeb;
        }
        .servidor.lleno {
            border-color: #ef4444;
            background: #fef2f2;
        }
        .servidor-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        .servidor-header h3 {
            color: #1f2937;
            font-size: 24px;
        }
        .badge {
            padding: 8px 16px;
            border-radius: 6px;
            font-size: 14px;
            font-weight: bold;
        }
        .badge-normal {
            background: #d1fae5;
            color: #065f46;
        }
        .badge-medio {
            background: #fef3c7;
            color: #92400e;
        }
        .badge-lleno {
            background: #fee2e2;
            color: #991b1b;
        }
        .progress {
            margin-bottom: 20px;
        }
        .progress-info {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
            font-size: 16px;
            font-weight: 600;
        }
        .progress-bar-bg {
            height: 12px;
            background: #e5e7eb;
            border-radius: 6px;
            overflow: hidden;
        }
        .progress-bar {
            height: 100%;
            background: #10b981;
            transition: width 0.3s ease;
        }
        .progress-bar.medio {
            background: #f59e0b;
        }
        .progress-bar.lleno {
            background: #ef4444;
        }
        .peticiones {
            max-height: 250px;
            overflow-y: auto;
        }
        .peticion {
            background: #f9fafb;
            padding: 12px;
            border-radius: 6px;
            margin-bottom: 8px;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
            border-left: 4px solid #3b82f6;
        }
        .spinner {
            width: 16px;
            height: 16px;
            border: 3px solid #e5e7eb;
            border-top-color: #3b82f6;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        .logs {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .logs h2 {
            margin-bottom: 16px;
            color: #1f2937;
            font-size: 22px;
        }
        .log-container {
            background: #1f2937;
            color: #10b981;
            padding: 20px;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            max-height: 350px;
            overflow-y: auto;
        }
        .log-entry {
            margin-bottom: 6px;
            line-height: 1.6;
        }
        .log-success { color: #10b981; }
        .log-error { color: #ef4444; }
        .log-info { color: #60a5fa; }
        .log-warning { color: #f59e0b; }
        .redirect-warning {
            background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
            border: 4px solid #f59e0b;
            padding: 25px;
            border-radius: 12px;
            margin-bottom: 24px;
            text-align: center;
            display: none;
            animation: pulse 1s ease-in-out infinite;
        }
        .redirect-warning.show {
            display: block;
        }
        .redirect-warning h3 {
            color: #92400e;
            margin-bottom: 12px;
            font-size: 24px;
        }
        .redirect-warning p {
            color: #78350f;
            font-size: 16px;
            font-weight: 600;
        }
        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.03); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="server-badge">
            <h1>🖥️ SERVIDOR {{ servidor_id }}</h1>
            <p>Puerto: {{ puerto }} | Pool Size: <span id="poolSize">{{ max_conexiones }}</span> conexiones</p>
        </div>

        <div class="server-info">
            <h2>✅ Estás conectado al Servidor {{ servidor_id }}</h2>
            <p>
                Cuando este servidor alcance el 50% de su capacidad ({{ (max_conexiones / 2)|int }} conexiones),
                se abrirá automáticamente el Servidor {{ servidor_id + 1 }} en una nueva pestaña
            </p>
        </div>

        <div class="redirect-warning" id="redirectWarning">
            <h3>⚠️ ¡Abriendo Servidor {{ servidor_id + 1 }}!</h3>
            <p>El pool ha alcanzado el 50% - Redirigiendo en nueva pestaña...</p>
        </div>

        <div class="controls">
            <div class="pool-config">
                <h3>⚙️ Configuración del Pool</h3>
                <div class="pool-input-group">
                    <input type="number" id="poolSizeInput" class="pool-input" 
                           value="{{ max_conexiones }}" min="2" max="20" 
                           placeholder="Tamaño del pool (2-20)">
                    <button class="pool-btn" onclick="cambiarTamanoPool()">
                        Cambiar Tamaño
                    </button>
                </div>
            </div>

            <h2 style="margin-bottom: 16px;">Panel de Control</h2>
            <div class="button-grid">
                <button class="btn btn-get" onclick="enviarPeticion('GET')">GET</button>
                <button class="btn btn-post" onclick="enviarPeticion('POST')">POST</button>
                <button class="btn btn-put" onclick="enviarPeticion('PUT')">PUT</button>
                <button class="btn btn-delete" onclick="enviarPeticion('DELETE')">DELETE</button>
            </div>
            <button class="btn btn-reset" onclick="reiniciarSistema()" style="width: 100%;">
                🔄 Reiniciar Sistema
            </button>
        </div>

        <div class="status-grid">
            <div class="status-card">
                <div class="status-label">Conexiones Activas</div>
                <div class="status-value" id="conexionesActivas">0</div>
            </div>
            <div class="status-card">
                <div class="status-label">Total Peticiones</div>
                <div class="status-value" id="totalPeticiones" style="color: #10b981;">0</div>
            </div>
            <div class="status-card">
                <div class="status-label">Servidores Totales</div>
                <div class="status-value" id="totalServidores" style="color: #f59e0b;">0</div>
            </div>
        </div>

        <div id="servidorActual"></div>

        <div class="logs">
            <h2>📋 Logs del Sistema</h2>
            <div class="log-container" id="logs"></div>
        </div>
    </div>

    <script>
        const SERVIDOR_ID = {{ servidor_id }};
        const PUERTO = {{ puerto }};
        let yaRedirigido = false;

        function actualizarUI() {
            fetch('/estado')
                .then(res => res.json())
                .then(data => {
                    const servidor = data.servidor;
                    const todosServidores = data.todos_servidores;
                    const siguienteServidor = data.siguiente_servidor;
                    
                    // Actualizar estadísticas
                    document.getElementById('conexionesActivas').textContent = servidor.conexiones;
                    document.getElementById('totalPeticiones').textContent = data.total_peticiones;
                    document.getElementById('totalServidores').textContent = todosServidores.length;
                    document.getElementById('poolSize').textContent = servidor.max_conexiones;
                    document.getElementById('poolSizeInput').value = servidor.max_conexiones;

                    // Determinar estado del servidor
                    const porcentaje = (servidor.conexiones / servidor.max_conexiones) * 100;
                    let estado = 'normal';
                    let badgeClass = 'badge-normal';
                    let badgeText = 'DISPONIBLE';
                    let progressClass = '';
                    let borderClass = '';

                    if (porcentaje >= 100) {
                        estado = 'lleno';
                        badgeClass = 'badge-lleno';
                        badgeText = 'LLENO';
                        progressClass = 'lleno';
                        borderClass = 'lleno';
                    } else if (porcentaje >= 50) {
                        estado = 'medio';
                        badgeClass = 'badge-medio';
                        badgeText = 'MEDIO LLENO - REDIRIGIENDO';
                        progressClass = 'medio';
                        borderClass = 'medio-lleno';
                    }

                    // Mostrar servidor actual
                    const servidorDiv = document.getElementById('servidorActual');
                    servidorDiv.innerHTML = `
                        <div class="servidor ${borderClass}">
                            <div class="servidor-header">
                                <h3>🖥️ Servidor ${servidor.id} (Puerto ${servidor.puerto})</h3>
                                <span class="badge ${badgeClass}">${badgeText}</span>
                            </div>
                            <div class="progress">
                                <div class="progress-info">
                                    <span>Conexiones</span>
                                    <strong>${servidor.conexiones}/${servidor.max_conexiones} (${porcentaje.toFixed(0)}%)</strong>
                                </div>
                                <div class="progress-bar-bg">
                                    <div class="progress-bar ${progressClass}" 
                                         style="width: ${porcentaje}%"></div>
                                </div>
                            </div>
                            <div>
                                <strong style="display: block; margin-bottom: 12px; color: #6b7280; font-size: 16px;">
                                    Peticiones Activas:
                                </strong>
                                <div class="peticiones">
                                    ${servidor.peticiones.length === 0 ? 
                                        '<div style="text-align: center; color: #9ca3af; padding: 20px;">Sin peticiones activas</div>' :
                                        servidor.peticiones.map(p => `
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
                    `;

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

                    // Verificar si debe redirigir y si hay siguiente servidor disponible
                    if (porcentaje >= 50 && !yaRedirigido && siguienteServidor) {
                        yaRedirigido = true;
                        document.getElementById('redirectWarning').classList.add('show');
                        
                        console.log('Abriendo servidor:', siguienteServidor.puerto);
                        
                        setTimeout(() => {
                            const nuevaUrl = `http://localhost:${siguienteServidor.puerto}`;
                            console.log('URL del nuevo servidor:', nuevaUrl);
                            window.open(nuevaUrl, '_blank');
                        }, 1500);
                    }

                    // Ocultar advertencia si ya no está al 50%
                    if (porcentaje < 50) {
                        yaRedirigido = false;
                        document.getElementById('redirectWarning').classList.remove('show');
                    }
                });
        }

        function enviarPeticion(metodo) {
            fetch('/peticion', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ metodo: metodo })
            }).then(() => actualizarUI());
        }

        function cambiarTamanoPool() {
            const nuevoTamano = parseInt(document.getElementById('poolSizeInput').value);
            if (nuevoTamano < 2 || nuevoTamano > 20) {
                alert('El tamaño del pool debe estar entre 2 y 20');
                return;
            }

            fetch('/cambiar_pool', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ tamano: nuevoTamano })
            })
            .then(res => res.json())
            .then(data => {
                alert(data.mensaje);
                yaRedirigido = false;
                actualizarUI();
            });
        }

        function reiniciarSistema() {
            if (confirm('¿Estás seguro de reiniciar todo el sistema?')) {
                fetch('/reiniciar', { method: 'POST' })
                    .then(() => {
                        yaRedirigido = false;
                        actualizarUI();
                    });
            }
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
        return render_template_string(
            HTML_TEMPLATE,
            servidor_id=servidor_id,
            puerto=puerto,
            max_conexiones=tamano_pool
        )

    @app.route('/estado')
    def obtener_estado():
        with lock:
            servidor = servidores[servidor_id]
            siguiente = servidores.get(servidor_id + 1)
            
            return jsonify({
                'servidor': servidor.to_dict(),
                'todos_servidores': [s.to_dict() for s in servidores.values()],
                'siguiente_servidor': siguiente.to_dict() if siguiente else None,
                'logs': logs.copy(),
                'total_peticiones': contador_peticiones
            })

    @app.route('/peticion', methods=['POST'])
    def procesar_peticion():
        global contador_peticiones, tamano_pool_global
        
        metodo = request.json.get('metodo', 'GET')
        servidor = servidores[servidor_id]
        
        with lock:
            contador_peticiones += 1
            peticion_id = contador_peticiones
        
        # Verificar si debe crear el siguiente servidor
        if servidor.debe_redirigir() and not servidor.servidor_siguiente_creado:
            servidor.servidor_siguiente_creado = True
            nuevo_id = servidor_id + 1
            nuevo_puerto = 5000 + nuevo_id - 1
            
            # Verificar si el servidor ya existe
            if nuevo_id not in servidores and nuevo_puerto not in servidores_iniciados:
                servidores_iniciados.add(nuevo_puerto)
                agregar_log(f"⚠️ Servidor {servidor_id} alcanzó el 50% ({servidor.conexiones}/{servidor.max_conexiones})", "warning")
                agregar_log(f"🚀 Creando Servidor {nuevo_id} en puerto {nuevo_puerto}...", "info")
                
                # Iniciar nuevo servidor en un thread separado
                def iniciar_nuevo_servidor():
                    time.sleep(0.5)
                    try:
                        nuevo_app = crear_app_servidor(nuevo_id, nuevo_puerto, servidor.max_conexiones)
                        agregar_log(f"✅ Servidor {nuevo_id} listo en http://localhost:{nuevo_puerto}", "success")
                        nuevo_app.run(host='0.0.0.0', port=nuevo_puerto, debug=False, use_reloader=False)
                    except Exception as e:
                        agregar_log(f"❌ Error al crear Servidor {nuevo_id}: {str(e)}", "error")
                
                thread = threading.Thread(target=iniciar_nuevo_servidor, daemon=True)
                thread.start()
        
        # Procesar petición en el servidor actual
        def procesar():
            if not servidor.tiene_espacio():
                agregar_log(f"❌ Servidor {servidor_id}: LLENO - Petición rechazada", "error")
                return
            
            peticion = {
                'id': peticion_id,
                'metodo': metodo
            }
            
            servidor.agregar_conexion(peticion)
            agregar_log(f"📥 Servidor {servidor_id}: {metodo} /api/resource/{peticion_id} ({servidor.conexiones}/{servidor.max_conexiones})", "info")
            
            time.sleep(2)
            
            servidor.liberar_conexion(peticion_id)
            agregar_log(f"✅ Servidor {servidor_id}: {metodo} completado ({servidor.conexiones}/{servidor.max_conexiones})", "success")
        
        threading.Thread(target=procesar, daemon=True).start()
        
        return jsonify({'status': 'ok'})

    @app.route('/cambiar_pool', methods=['POST'])
    def cambiar_pool():
        global tamano_pool_global
        nuevo_tamano = request.json.get('tamano', 4)
        
        if nuevo_tamano < 2 or nuevo_tamano > 20:
            return jsonify({'error': 'Tamaño inválido'}), 400
        
        with lock:
            servidor = servidores[servidor_id]
            servidor.max_conexiones = nuevo_tamano
            servidor.servidor_siguiente_creado = False  # Resetear flag
            tamano_pool_global = nuevo_tamano
            agregar_log(f"⚙️ Servidor {servidor_id}: Tamaño del pool cambiado a {nuevo_tamano}", "info")
        
        return jsonify({'mensaje': f'Tamaño del pool actualizado a {nuevo_tamano} conexiones'})

    @app.route('/reiniciar', methods=['POST'])
    def reiniciar():
        global servidores, logs, contador_peticiones, servidores_iniciados
        
        with lock:
            # Limpiar todo excepto el servidor actual
            logs.clear()
            contador_peticiones = 0
            
            # Resetear solo el servidor actual
            servidor = servidores.get(servidor_id)
            if servidor:
                servidor.conexiones = 0
                servidor.peticiones = []
                servidor.servidor_siguiente_creado = False
            
            agregar_log(f"🔄 Servidor {servidor_id} reiniciado", "success")
        
        return jsonify({'status': 'ok'})

    return app

# Inicializar el sistema
print("=" * 70)
print("🚀 SISTEMA DE SERVIDORES CON POOL DE CONEXIONES")
print("=" * 70)
print("\n📍 Servidor 1 iniciando en: http://localhost:5000")
print("\n⚙️  Configuración:")
print("   - Tamaño inicial del pool: 4 conexiones")
print("   - Redirección automática al 50% de capacidad (2 conexiones)")
print("   - Tamaño del pool configurable por el usuario")
print("\n🔧 Funcionamiento:")
print("   1. Envía peticiones (GET, POST, PUT, DELETE)")
print("   2. Al llegar al 50%, se crea automáticamente Servidor 2")
print("   3. Se abre Servidor 2 en una nueva pestaña del navegador")
print("   4. Cada servidor muestra su número y puerto")
print("\n💡 Prueba:")
print("   - Con pool de 4: envía 2 peticiones seguidas")
print("   - Verás cómo se abre el Servidor 2 automáticamente")
print("\n🛑 Presiona Ctrl+C para detener\n")
print("=" * 70)

if __name__ == '__main__':
    app1 = crear_app_servidor(1, 5000, tamano_pool_global)
    servidores_iniciados.add(5000)
    agregar_log("🚀 Servidor 1 iniciado en puerto 5000", "success")
    app1.run(host='0.0.0.0', port=5000, debug=False)