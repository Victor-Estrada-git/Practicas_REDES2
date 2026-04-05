import socket
import threading
import json
from datetime import datetime

class ServidorChat:
    def __init__(self, host='0.0.0.0', puerto=5555):
        self.host = host
        self.puerto = puerto
        self.servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.clientes = {}  # {socket: nombre_usuario}
        self.salas = {'General': []}  # {nombre_sala: [sockets]}
        self.historial = {}  # {nombre_sala: [mensajes]}
        self.historial_privado = {}  # {(usuario1, usuario2): [mensajes]}
        self.lock = threading.Lock()
        
    def iniciar(self):
        self.servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.servidor.bind((self.host, self.puerto))
        self.servidor.listen()
        print(f"[SERVIDOR] Escuchando en {self.host}:{self.puerto}")
        
        while True:
            cliente, direccion = self.servidor.accept()
            thread = threading.Thread(target=self.manejar_cliente, args=(cliente, direccion))
            thread.daemon = True
            thread.start()
    
    def obtener_clave_privada(self, usuario1, usuario2):
        """Crear clave única para conversación privada"""
        return tuple(sorted([usuario1, usuario2]))
    
    def manejar_cliente(self, cliente, direccion):
        print(f"[NUEVA CONEXIÓN] {direccion} conectado")
        nombre_usuario = None
        sala_actual = None
        buffer = ""
        
        try:
            while True:
                # Recibir datos en chunks más grandes para audio
                data = cliente.recv(65536).decode('utf-8')
                if not data:
                    break
                
                buffer += data
                
                # Procesar mensajes completos separados por newline
                while '\n' in buffer:
                    linea, buffer = buffer.split('\n', 1)
                    if linea.strip():
                        try:
                            datos = json.loads(linea)
                            self.procesar_mensaje(cliente, datos, nombre_usuario, sala_actual)
                            
                            # Actualizar nombre_usuario y sala_actual si cambiaron
                            if datos.get('tipo') == 'login':
                                nombre_usuario = datos['usuario']
                                sala_actual = 'General'
                            elif datos.get('tipo') == 'cambiar_sala':
                                sala_actual = datos['sala']
                        except json.JSONDecodeError as e:
                            print(f"[ERROR JSON] {e}")
                            continue
                        
        except Exception as e:
            print(f"[ERROR] {e}")
        finally:
            with self.lock:
                if cliente in self.clientes:
                    nombre_usuario = self.clientes[cliente]
                    del self.clientes[cliente]
                    
                    # Remover de todas las salas
                    for sala, usuarios in self.salas.items():
                        if cliente in usuarios:
                            usuarios.remove(cliente)
                            self.broadcast_sala(sala, {
                                'tipo': 'sistema',
                                'mensaje': f'{nombre_usuario} se ha desconectado',
                                'timestamp': datetime.now().strftime('%H:%M:%S')
                            })
                            self.actualizar_usuarios_sala(sala)
                    
                    # Actualizar lista de usuarios globales
                    self.actualizar_usuarios_globales()
                    
                    print(f"[DESCONEXIÓN] {nombre_usuario} desconectado")
            
            cliente.close()
    
    def procesar_mensaje(self, cliente, datos, nombre_usuario, sala_actual):
        """Procesar un mensaje recibido"""
        tipo = datos.get('tipo')
        
        if tipo == 'login':
            nombre_usuario = datos['usuario']
            sala_actual = 'General'
            
            with self.lock:
                self.clientes[cliente] = nombre_usuario
                self.salas['General'].append(cliente)
                
                # Enviar salas disponibles
                self.enviar_a_cliente(cliente, {
                    'tipo': 'salas',
                    'salas': list(self.salas.keys())
                })
                
                # Enviar historial de la sala General (sin audio para reducir tamaño)
                if 'General' in self.historial:
                    historial_filtrado = []
                    for msg in self.historial['General']:
                        if msg.get('tipo') != 'audio':
                            historial_filtrado.append(msg)
                    
                    self.enviar_a_cliente(cliente, {
                        'tipo': 'historial',
                        'mensajes': historial_filtrado
                    })
                
                # Notificar a todos en la sala
                self.broadcast_sala('General', {
                    'tipo': 'sistema',
                    'mensaje': f'{nombre_usuario} se ha unido a la sala',
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                }, excluir=None)
                
                # Actualizar lista de usuarios en sala
                self.actualizar_usuarios_sala('General')
                
                # Enviar lista de usuarios globales a todos
                self.actualizar_usuarios_globales()
        
        elif tipo == 'mensaje':
            contenido = datos['contenido']
            
            mensaje_obj = {
                'tipo': 'mensaje',
                'usuario': nombre_usuario,
                'contenido': contenido,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }
            
            with self.lock:
                # Guardar en historial
                if sala_actual not in self.historial:
                    self.historial[sala_actual] = []
                self.historial[sala_actual].append(mensaje_obj)
                
                # Broadcast a la sala
                self.broadcast_sala(sala_actual, mensaje_obj)
        
        elif tipo == 'mensaje_privado':
            destinatario = datos['destinatario']
            contenido = datos['contenido']
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            # Mensaje para el destinatario
            mensaje_destino = {
                'tipo': 'mensaje_privado',
                'remitente': nombre_usuario,
                'contenido': contenido,
                'timestamp': timestamp
            }
            
            # Eco para el remitente
            mensaje_eco = {
                'tipo': 'mensaje_privado_eco',
                'destinatario': destinatario,
                'contenido': contenido,
                'timestamp': timestamp
            }
            
            with self.lock:
                # Guardar en historial privado
                clave = self.obtener_clave_privada(nombre_usuario, destinatario)
                if clave not in self.historial_privado:
                    self.historial_privado[clave] = []
                
                historial_msg = {
                    'tipo': 'mensaje',
                    'usuario': nombre_usuario,
                    'contenido': contenido,
                    'timestamp': timestamp
                }
                self.historial_privado[clave].append(historial_msg)
                
                # Enviar al destinatario
                socket_destino = self.obtener_socket_usuario(destinatario)
                if socket_destino:
                    self.enviar_a_cliente(socket_destino, mensaje_destino)
                
                # Enviar eco al remitente
                self.enviar_a_cliente(cliente, mensaje_eco)
        
        elif tipo == 'emoji_privado':
            destinatario = datos['destinatario']
            emoji = datos['emoji']
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            mensaje_destino = {
                'tipo': 'mensaje_privado',
                'remitente': nombre_usuario,
                'contenido': emoji,
                'timestamp': timestamp
            }
            
            mensaje_eco = {
                'tipo': 'mensaje_privado_eco',
                'destinatario': destinatario,
                'contenido': emoji,
                'timestamp': timestamp
            }
            
            with self.lock:
                clave = self.obtener_clave_privada(nombre_usuario, destinatario)
                if clave not in self.historial_privado:
                    self.historial_privado[clave] = []
                
                historial_msg = {
                    'tipo': 'mensaje',
                    'usuario': nombre_usuario,
                    'contenido': emoji,
                    'timestamp': timestamp
                }
                self.historial_privado[clave].append(historial_msg)
                
                socket_destino = self.obtener_socket_usuario(destinatario)
                if socket_destino:
                    self.enviar_a_cliente(socket_destino, mensaje_destino)
                
                self.enviar_a_cliente(cliente, mensaje_eco)
        
        elif tipo == 'audio_privado':
            destinatario = datos['destinatario']
            audio_data = datos['audio_data']
            duracion = datos['duracion']
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            mensaje_destino = {
                'tipo': 'audio_privado',
                'remitente': nombre_usuario,
                'audio_data': audio_data,
                'duracion': duracion,
                'timestamp': timestamp
            }
            
            mensaje_eco = {
                'tipo': 'audio_privado_eco',
                'destinatario': destinatario,
                'audio_data': audio_data,
                'duracion': duracion,
                'timestamp': timestamp
            }
            
            with self.lock:
                # NO guardar audio en historial privado (ocupa mucho espacio)
                
                # Enviar al destinatario
                socket_destino = self.obtener_socket_usuario(destinatario)
                if socket_destino:
                    self.enviar_a_cliente(socket_destino, mensaje_destino)
                
                # Enviar eco al remitente
                self.enviar_a_cliente(cliente, mensaje_eco)
        
        elif tipo == 'solicitar_historial_privado':
            otro_usuario = datos['usuario']
            
            with self.lock:
                clave = self.obtener_clave_privada(nombre_usuario, otro_usuario)
                mensajes = self.historial_privado.get(clave, [])
                
                # Filtrar audios del historial
                mensajes_filtrados = [msg for msg in mensajes if msg.get('tipo') != 'audio']
                
                self.enviar_a_cliente(cliente, {
                    'tipo': 'historial_privado',
                    'mensajes': mensajes_filtrados
                })
        
        elif tipo == 'solicitar_historial_sala':
            sala = datos['sala']
            
            with self.lock:
                mensajes = self.historial.get(sala, [])
                
                # Filtrar audios del historial
                mensajes_filtrados = [msg for msg in mensajes if msg.get('tipo') != 'audio']
                
                self.enviar_a_cliente(cliente, {
                    'tipo': 'historial',
                    'mensajes': mensajes_filtrados
                })
        
        elif tipo == 'cambiar_sala':
            nueva_sala = datos['sala']
            
            with self.lock:
                # Salir de la sala actual
                if sala_actual and cliente in self.salas.get(sala_actual, []):
                    self.salas[sala_actual].remove(cliente)
                    self.broadcast_sala(sala_actual, {
                        'tipo': 'sistema',
                        'mensaje': f'{nombre_usuario} ha salido de la sala',
                        'timestamp': datetime.now().strftime('%H:%M:%S')
                    })
                    self.actualizar_usuarios_sala(sala_actual)
                
                # Entrar a la nueva sala
                if nueva_sala not in self.salas:
                    self.salas[nueva_sala] = []
                
                self.salas[nueva_sala].append(cliente)
                sala_actual = nueva_sala
                
                # Enviar historial de la nueva sala (sin audios)
                if nueva_sala in self.historial:
                    historial_filtrado = [msg for msg in self.historial[nueva_sala] if msg.get('tipo') != 'audio']
                    self.enviar_a_cliente(cliente, {
                        'tipo': 'historial',
                        'mensajes': historial_filtrado
                    })
                
                # Notificar entrada
                self.broadcast_sala(nueva_sala, {
                    'tipo': 'sistema',
                    'mensaje': f'{nombre_usuario} se ha unido a la sala',
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                })
                
                # Actualizar lista de usuarios
                self.actualizar_usuarios_sala(nueva_sala)
                
                # Actualizar lista de salas para todos
                self.broadcast_global({
                    'tipo': 'salas',
                    'salas': list(self.salas.keys())
                })
        
        elif tipo == 'emoji':
            emoji = datos['emoji']
            mensaje_obj = {
                'tipo': 'mensaje',
                'usuario': nombre_usuario,
                'contenido': emoji,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }
            
            with self.lock:
                if sala_actual not in self.historial:
                    self.historial[sala_actual] = []
                self.historial[sala_actual].append(mensaje_obj)
                self.broadcast_sala(sala_actual, mensaje_obj)
        
        elif tipo == 'sticker':
            sticker = datos['sticker']
            mensaje_obj = {
                'tipo': 'sticker',
                'usuario': nombre_usuario,
                'sticker': sticker,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }
            
            with self.lock:
                if sala_actual not in self.historial:
                    self.historial[sala_actual] = []
                self.historial[sala_actual].append(mensaje_obj)
                self.broadcast_sala(sala_actual, mensaje_obj)
        
        elif tipo == 'audio':
            audio_data = datos['audio_data']
            duracion = datos['duracion']
            
            mensaje_obj = {
                'tipo': 'audio',
                'usuario': nombre_usuario,
                'audio_data': audio_data,
                'duracion': duracion,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }
            
            with self.lock:
                # NO guardar en historial (ocupa demasiado espacio)
                # Solo broadcast en tiempo real
                self.broadcast_sala(sala_actual, mensaje_obj)
    
    def obtener_socket_usuario(self, nombre_usuario):
        """Obtener socket de un usuario por su nombre"""
        for socket_cliente, nombre in self.clientes.items():
            if nombre == nombre_usuario:
                return socket_cliente
        return None
    
    def broadcast_sala(self, sala, mensaje, excluir=None):
        """Enviar mensaje a todos los clientes de una sala"""
        if sala in self.salas:
            for cliente in self.salas[sala]:
                if cliente != excluir:
                    self.enviar_a_cliente(cliente, mensaje)
    
    def broadcast_global(self, mensaje):
        """Enviar mensaje a todos los clientes conectados"""
        for cliente in self.clientes.keys():
            self.enviar_a_cliente(cliente, mensaje)
    
    def enviar_a_cliente(self, cliente, mensaje):
        """Enviar mensaje a un cliente específico con newline al final"""
        try:
            # Agregar newline como delimitador
            data = json.dumps(mensaje) + '\n'
            cliente.send(data.encode('utf-8'))
        except Exception as e:
            print(f"[ERROR ENVIO] {e}")
    
    def actualizar_usuarios_sala(self, sala):
        """Enviar lista actualizada de usuarios en una sala"""
        if sala in self.salas:
            usuarios = [self.clientes[c] for c in self.salas[sala] if c in self.clientes]
            self.broadcast_sala(sala, {
                'tipo': 'usuarios',
                'usuarios': usuarios
            })
    
    def actualizar_usuarios_globales(self):
        """Enviar lista de todos los usuarios conectados a todos los clientes"""
        usuarios = sorted(list(self.clientes.values()))
        print(f"[USUARIOS GLOBALES] Enviando lista: {usuarios}")
        self.broadcast_global({
            'tipo': 'usuarios_globales',
            'usuarios': usuarios
        })

if __name__ == "__main__":
    servidor = ServidorChat()
    print("[INICIANDO] Servidor de chat iniciando...")
    servidor.iniciar()