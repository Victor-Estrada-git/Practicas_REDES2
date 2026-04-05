import socket
import threading
import json
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
from datetime import datetime
import base64
import wave
import io


try:
    import pyaudio
    AUDIO_DISPONIBLE = True
except ImportError:
    AUDIO_DISPONIBLE = False
    print("pyaudio no está instalado. Funcionalidad de audio desactivada.")
    print("Para habilitar audio, instala: pip install pyaudio")

class ClienteChat:
    def __init__(self):
        self.socket = None
        self.conectado = False
        self.nombre_usuario = None
        self.sala_actual = None
        self.interfaz_lista = False
        self.chat_privado_abierto = None  # Usuario con el que se tiene chat privado abierto
        self.usuarios_globales = []  # Lista de todos los usuarios conectados
        
        # Audio
        self.grabando = False
        self.frames_audio = []
        
        # Inicializar referencias a widgets
        self.listbox_salas = None
        self.listbox_usuarios = None
        self.listbox_usuarios_globales = None
        self.text_chat = None
        self.lbl_sala = None
        self.text_input = None
        self.frame_botones_extra = None
        
        # Crear ventana principal
        self.root = tk.Tk()
        self.root.title("Chat Cliente")
        self.root.geometry("1100x650")
        self.root.configure(bg="#2c3e50")
        
        # Configurar estilo
        self.configurar_estilo()
        
        # Mostrar pantalla de login
        self.mostrar_login()
        
    def configurar_estilo(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('TButton', 
                       background="#3498db", 
                       foreground="white",
                       borderwidth=0,
                       focuscolor='none',
                       padding=6)
        style.map('TButton',
                 background=[('active', '#2980b9')])
        
        style.configure('TFrame', background="#2c3e50")
        style.configure('TLabel', 
                       background="#2c3e50", 
                       foreground="white",
                       font=('Arial', 10))
        
    def mostrar_login(self):
        """Pantalla de inicio de sesión"""
        self.frame_login = tk.Frame(self.root, bg="#2c3e50")
        self.frame_login.pack(expand=True, fill='both')
        
        titulo = tk.Label(self.frame_login, 
                         text="💬 Chat Application",
                         font=("Arial", 28, "bold"),
                         bg="#2c3e50",
                         fg="#ecf0f1")
        titulo.pack(pady=40)
        
        frame_campos = tk.Frame(self.frame_login, bg="#34495e", padx=40, pady=30)
        frame_campos.pack(pady=20)
        
        tk.Label(frame_campos, 
                text="Nombre de Usuario:",
                font=("Arial", 12),
                bg="#34495e",
                fg="#ecf0f1").grid(row=0, column=0, sticky='w', pady=10)
        
        self.entry_usuario = tk.Entry(frame_campos, 
                                      font=("Arial", 12),
                                      width=25,
                                      bg="#ecf0f1",
                                      relief='flat')
        self.entry_usuario.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(frame_campos,
                text="Dirección del Servidor:",
                font=("Arial", 12),
                bg="#34495e",
                fg="#ecf0f1").grid(row=1, column=0, sticky='w', pady=10)
        
        self.entry_servidor = tk.Entry(frame_campos,
                                       font=("Arial", 12),
                                       width=25,
                                       bg="#ecf0f1",
                                       relief='flat')
        self.entry_servidor.insert(0, "localhost")
        self.entry_servidor.grid(row=1, column=1, padx=10, pady=10)
        
        tk.Label(frame_campos,
                text="Puerto:",
                font=("Arial", 12),
                bg="#34495e",
                fg="#ecf0f1").grid(row=2, column=0, sticky='w', pady=10)
        
        self.entry_puerto = tk.Entry(frame_campos,
                                     font=("Arial", 12),
                                     width=25,
                                     bg="#ecf0f1",
                                     relief='flat')
        self.entry_puerto.insert(0, "5555")
        self.entry_puerto.grid(row=2, column=1, padx=10, pady=10)
        
        btn_conectar = tk.Button(frame_campos,
                                text="🚀 Conectar",
                                font=("Arial", 14, "bold"),
                                bg="#27ae60",
                                fg="white",
                                relief='flat',
                                padx=20,
                                pady=10,
                                cursor="hand2",
                                command=self.conectar)
        btn_conectar.grid(row=3, column=0, columnspan=2, pady=20)
        
        self.entry_usuario.bind('<Return>', lambda e: self.conectar())
        self.entry_servidor.bind('<Return>', lambda e: self.conectar())
        self.entry_puerto.bind('<Return>', lambda e: self.conectar())
        
    def conectar(self):
        """Conectar al servidor"""
        usuario = self.entry_usuario.get().strip()
        servidor = self.entry_servidor.get().strip()
        puerto = self.entry_puerto.get().strip()
        
        if not usuario:
            messagebox.showerror("Error", "Por favor ingresa un nombre de usuario")
            return
        
        try:
            puerto = int(puerto)
        except ValueError:
            messagebox.showerror("Error", "Puerto inválido")
            return
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((servidor, puerto))
            self.conectado = True
            self.nombre_usuario = usuario
            
            self.enviar_mensaje({'tipo': 'login', 'usuario': usuario})
            
            thread = threading.Thread(target=self.recibir_mensajes, daemon=True)
            thread.start()
            
            self.frame_login.destroy()
            self.mostrar_chat()
            
        except Exception as e:
            messagebox.showerror("Error de Conexión", f"No se pudo conectar al servidor:\n{str(e)}")
    
    def mostrar_chat(self):
        """Interfaz principal del chat"""
        self.frame_chat = tk.Frame(self.root, bg="#2c3e50")
        self.frame_chat.pack(expand=True, fill='both')
        
        # Header
        header = tk.Frame(self.frame_chat, bg="#34495e", height=50)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header,
                text=f"👤 {self.nombre_usuario}",
                font=("Arial", 14, "bold"),
                bg="#34495e",
                fg="#ecf0f1").pack(side='left', padx=20)
        
        self.lbl_sala = tk.Label(header,
                                text="🏠 Sala: General",
                                font=("Arial", 12),
                                bg="#34495e",
                                fg="#95a5a6")
        self.lbl_sala.pack(side='left', padx=20)
        
        btn_desconectar = tk.Button(header,
                                   text="❌ Desconectar",
                                   font=("Arial", 10),
                                   bg="#e74c3c",
                                   fg="white",
                                   relief='flat',
                                   cursor="hand2",
                                   command=self.desconectar)
        btn_desconectar.pack(side='right', padx=20)
        
        # Frame contenido (chat + sidebars)
        frame_contenido = tk.Frame(self.frame_chat, bg="#2c3e50")
        frame_contenido.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Sidebar izquierdo (Salas y Usuarios de sala)
        sidebar_izq = tk.Frame(frame_contenido, bg="#34495e", width=200)
        sidebar_izq.pack(side='left', fill='y', padx=(0, 10))
        sidebar_izq.pack_propagate(False)
        
        tk.Label(sidebar_izq,
                text="🏠 SALAS",
                font=("Arial", 11, "bold"),
                bg="#34495e",
                fg="#ecf0f1").pack(pady=(10, 5))
        
        frame_salas = tk.Frame(sidebar_izq, bg="#34495e")
        frame_salas.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.listbox_salas = tk.Listbox(frame_salas,
                                        font=("Arial", 9),
                                        bg="#2c3e50",
                                        fg="#ecf0f1",
                                        selectbackground="#3498db",
                                        selectforeground="white",
                                        relief='flat',
                                        activestyle='none')
        self.listbox_salas.pack(fill='both', expand=True)
        self.listbox_salas.bind('<<ListboxSelect>>', self.cambiar_sala)
        
        btn_nueva_sala = tk.Button(sidebar_izq,
                                   text="➕ Nueva Sala",
                                   font=("Arial", 8),
                                   bg="#16a085",
                                   fg="white",
                                   relief='flat',
                                   cursor="hand2",
                                   command=self.crear_sala)
        btn_nueva_sala.pack(pady=5, padx=10, fill='x')
        
        tk.Label(sidebar_izq,
                text="👥 EN SALA",
                font=("Arial", 11, "bold"),
                bg="#34495e",
                fg="#ecf0f1").pack(pady=(15, 5))
        
        frame_usuarios = tk.Frame(sidebar_izq, bg="#34495e")
        frame_usuarios.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.listbox_usuarios = tk.Listbox(frame_usuarios,
                                           font=("Arial", 9),
                                           bg="#2c3e50",
                                           fg="#ecf0f1",
                                           selectbackground="#3498db",
                                           relief='flat',
                                           activestyle='none')
        self.listbox_usuarios.pack(fill='both', expand=True, pady=(0, 10))
        
        # Área principal de chat
        frame_chat_area = tk.Frame(frame_contenido, bg="#2c3e50")
        frame_chat_area.pack(side='left', expand=True, fill='both')
        
        self.text_chat = scrolledtext.ScrolledText(frame_chat_area,
                                                   wrap=tk.WORD,
                                                   font=("Arial", 11),
                                                   bg="#ecf0f1",
                                                   fg="#2c3e50",
                                                   relief='flat',
                                                   padx=10,
                                                   pady=10,
                                                   state='disabled')
        self.text_chat.pack(expand=True, fill='both')
        
        self.text_chat.tag_config('usuario', foreground="#2980b9", font=("Arial", 11, "bold"))
        self.text_chat.tag_config('sistema', foreground="#95a5a6", font=("Arial", 10, "italic"))
        self.text_chat.tag_config('timestamp', foreground="#7f8c8d", font=("Arial", 9))
        self.text_chat.tag_config('sticker', font=("Arial", 30))
        self.text_chat.tag_config('privado', foreground="#e74c3c", font=("Arial", 10, "italic"))
        
        # Frame de input
        frame_input = tk.Frame(frame_chat_area, bg="#34495e", height=120)
        frame_input.pack(fill='x', pady=(10, 0))
        frame_input.pack_propagate(False)
        
        # Botones de emoji, sticker y audio
        self.frame_botones_extra = tk.Frame(frame_input, bg="#34495e")
        self.frame_botones_extra.pack(fill='x', padx=10, pady=(5, 0))
        
        self.actualizar_botones_extra()
        
        # Campo de texto
        frame_envio = tk.Frame(frame_input, bg="#34495e")
        frame_envio.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.text_input = tk.Text(frame_envio,
                                 height=2,
                                 font=("Arial", 11),
                                 bg="#ecf0f1",
                                 fg="#2c3e50",
                                 relief='flat',
                                 wrap=tk.WORD)
        self.text_input.pack(side='left', expand=True, fill='both', padx=(0, 10))
        self.text_input.bind('<Return>', self.enviar_mensaje_texto)
        self.text_input.bind('<Shift-Return>', lambda e: None)
        
        btn_enviar = tk.Button(frame_envio,
                              text="📤\nEnviar",
                              font=("Arial", 10, "bold"),
                              bg="#27ae60",
                              fg="white",
                              relief='flat',
                              cursor="hand2",
                              width=8,
                              command=lambda: self.enviar_mensaje_texto(None))
        btn_enviar.pack(side='right')
        
        # Sidebar derecho (Usuarios globales)
        sidebar_der = tk.Frame(frame_contenido, bg="#34495e", width=200)
        sidebar_der.pack(side='right', fill='y', padx=(10, 0))
        sidebar_der.pack_propagate(False)
        
        tk.Label(sidebar_der,
                text="🌐 TODOS LOS USUARIOS",
                font=("Arial", 11, "bold"),
                bg="#34495e",
                fg="#ecf0f1").pack(pady=(10, 5))
        
        tk.Label(sidebar_der,
                text="(Doble click para chat privado)",
                font=("Arial", 8),
                bg="#34495e",
                fg="#95a5a6").pack(pady=(0, 5))
        
        frame_usuarios_globales = tk.Frame(sidebar_der, bg="#34495e")
        frame_usuarios_globales.pack(fill='both', expand=True, padx=10, pady=5)
        
        scrollbar = tk.Scrollbar(frame_usuarios_globales)
        scrollbar.pack(side='right', fill='y')
        
        self.listbox_usuarios_globales = tk.Listbox(frame_usuarios_globales,
                                                     font=("Arial", 9),
                                                     bg="#2c3e50",
                                                     fg="#ecf0f1",
                                                     selectbackground="#9b59b6",
                                                     selectforeground="white",
                                                     relief='flat',
                                                     activestyle='none',
                                                     yscrollcommand=scrollbar.set)
        self.listbox_usuarios_globales.pack(fill='both', expand=True)
        scrollbar.config(command=self.listbox_usuarios_globales.yview)
        
        self.listbox_usuarios_globales.bind('<Double-Button-1>', self.abrir_chat_privado)
        
        self.interfaz_lista = True
    
    def actualizar_botones_extra(self):
        """Actualizar botones de emojis, stickers y audio según el contexto"""
        if not self.frame_botones_extra:
            return
        
        # Limpiar botones existentes
        for widget in self.frame_botones_extra.winfo_children():
            widget.destroy()
        
        # Emojis (disponibles en salas y chats privados)
        emojis = ['😀', '😂', '❤️', '👍', '🎉', '🔥', '💯', '✨']
        for emoji in emojis:
            btn = tk.Button(self.frame_botones_extra,
                           text=emoji,
                           font=("Arial", 14),
                           bg="#2c3e50",
                           fg="white",
                           relief='flat',
                           cursor="hand2",
                           width=2,
                           command=lambda e=emoji: self.enviar_emoji(e))
            btn.pack(side='left', padx=2)
        
        tk.Label(self.frame_botones_extra,
                text="|",
                bg="#34495e",
                fg="#7f8c8d").pack(side='left', padx=5)
        
        # Stickers (solo en salas)
        if not self.chat_privado_abierto:
            stickers = ['🎯', '⚡', '🌟', '🎨', '🎵']
            for sticker in stickers:
                btn = tk.Button(self.frame_botones_extra,
                               text=sticker,
                               font=("Arial", 16),
                               bg="#2c3e50",
                               fg="white",
                               relief='flat',
                               cursor="hand2",
                               width=2,
                               command=lambda s=sticker: self.enviar_sticker(s))
                btn.pack(side='left', padx=2)
            
            tk.Label(self.frame_botones_extra,
                    text="|",
                    bg="#34495e",
                    fg="#7f8c8d").pack(side='left', padx=5)
        
        # Botón de audio
        if AUDIO_DISPONIBLE:
            if not self.grabando:
                btn_audio = tk.Button(self.frame_botones_extra,
                                     text="🎤 Grabar",
                                     font=("Arial", 10),
                                     bg="#e67e22",
                                     fg="white",
                                     relief='flat',
                                     cursor="hand2",
                                     command=self.iniciar_grabacion)
            else:
                btn_audio = tk.Button(self.frame_botones_extra,
                                     text="⏹️ Detener",
                                     font=("Arial", 10),
                                     bg="#c0392b",
                                     fg="white",
                                     relief='flat',
                                     cursor="hand2",
                                     command=self.detener_grabacion)
            btn_audio.pack(side='left', padx=5)
        
        # Botón para volver a sala si estamos en chat privado
        if self.chat_privado_abierto:
            btn_volver = tk.Button(self.frame_botones_extra,
                                  text="🔙 Volver a Sala",
                                  font=("Arial", 9),
                                  bg="#95a5a6",
                                  fg="white",
                                  relief='flat',
                                  cursor="hand2",
                                  command=self.volver_a_sala)
            btn_volver.pack(side='right', padx=5)
    
    def abrir_chat_privado(self, event):
        """Abrir chat privado con un usuario"""
        seleccion = self.listbox_usuarios_globales.curselection()
        if seleccion:
            usuario = self.listbox_usuarios_globales.get(seleccion[0]).replace('🟢 ', '').replace('• ', '')
            
            if usuario == self.nombre_usuario:
                messagebox.showinfo("Info", "No puedes chatear contigo mismo")
                return
            
            self.chat_privado_abierto = usuario
            self.lbl_sala.config(text=f"💬 Chat Privado con: {usuario}")
            
            # Limpiar chat
            if self.text_chat:
                self.text_chat.configure(state='normal')
                self.text_chat.delete('1.0', tk.END)
                self.text_chat.configure(state='disabled')
            
            # Actualizar botones (quitar stickers en privado)
            self.actualizar_botones_extra()
            
            # Solicitar historial privado
            self.enviar_mensaje({
                'tipo': 'solicitar_historial_privado',
                'usuario': usuario
            })
    
    def volver_a_sala(self):
        """Volver a la sala actual"""
        self.chat_privado_abierto = None
        if self.sala_actual:
            self.lbl_sala.config(text=f"🏠 Sala: {self.sala_actual}")
        
        # Actualizar botones (agregar stickers de nuevo)
        self.actualizar_botones_extra()
        
        # Limpiar y recargar sala
        if self.text_chat:
            self.text_chat.configure(state='normal')
            self.text_chat.delete('1.0', tk.END)
            self.text_chat.configure(state='disabled')
        
        # Solicitar historial de la sala
        self.enviar_mensaje({
            'tipo': 'solicitar_historial_sala',
            'sala': self.sala_actual
        })
    
    def iniciar_grabacion(self):
        """Iniciar grabación de audio"""
        if not AUDIO_DISPONIBLE:
            messagebox.showwarning("Audio no disponible", "Instala pyaudio para usar esta función:\npip install pyaudio")
            return
        
        self.grabando = True
        self.frames_audio = []
        self.actualizar_botones_extra()
        
        def grabar():
            CHUNK = 1024
            FORMAT = pyaudio.paInt16
            CHANNELS = 1
            RATE = 44100
            
            p = pyaudio.PyAudio()
            stream = p.open(format=FORMAT,
                          channels=CHANNELS,
                          rate=RATE,
                          input=True,
                          frames_per_buffer=CHUNK)
            
            while self.grabando:
                data = stream.read(CHUNK)
                self.frames_audio.append(data)
            
            stream.stop_stream()
            stream.close()
            p.terminate()
        
        thread = threading.Thread(target=grabar, daemon=True)
        thread.start()
    
    def detener_grabacion(self):
        """Detener grabación y enviar audio"""
        if not self.grabando:
            return
        
        self.grabando = False
        self.actualizar_botones_extra()
        
        if not self.frames_audio:
            return
        
        # Guardar audio en memoria
        CHANNELS = 1
        RATE = 44100
        SAMPWIDTH = 2
        
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(SAMPWIDTH)
            wf.setframerate(RATE)
            wf.writeframes(b''.join(self.frames_audio))
        
        audio_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
        duracion = len(self.frames_audio) / (RATE / 1024)
        
        if self.chat_privado_abierto:
            self.enviar_mensaje({
                'tipo': 'audio_privado',
                'destinatario': self.chat_privado_abierto,
                'audio_data': audio_data,
                'duracion': duracion
            })
        else:
            self.enviar_mensaje({
                'tipo': 'audio',
                'audio_data': audio_data,
                'duracion': duracion
            })
        
        self.frames_audio = []
    
    def reproducir_audio(self, audio_data):
        """Reproducir audio recibido"""
        if not AUDIO_DISPONIBLE:
            messagebox.showinfo("Audio no disponible", "Instala pyaudio para reproducir audios")
            return
        
        def reproducir():
            try:
                audio_bytes = base64.b64decode(audio_data)
                buffer = io.BytesIO(audio_bytes)
                
                with wave.open(buffer, 'rb') as wf:
                    p = pyaudio.PyAudio()
                    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                                  channels=wf.getnchannels(),
                                  rate=wf.getframerate(),
                                  output=True)
                    
                    data = wf.readframes(1024)
                    while data:
                        stream.write(data)
                        data = wf.readframes(1024)
                    
                    stream.stop_stream()
                    stream.close()
                    p.terminate()
            except Exception as e:
                print(f"Error reproduciendo audio: {e}")
        
        thread = threading.Thread(target=reproducir, daemon=True)
        thread.start()
    
    def agregar_mensaje_chat(self, usuario, contenido, timestamp, es_sistema=False, es_sticker=False, es_privado=False, es_audio=False, audio_data=None, duracion=0):
        """Agregar mensaje al área de chat"""
        if not self.interfaz_lista or not self.text_chat:
            return
            
        self.text_chat.configure(state='normal')
        
        if es_sistema:
            self.text_chat.insert(tk.END, f"[{timestamp}] ", 'timestamp')
            self.text_chat.insert(tk.END, f"{contenido}\n", 'sistema')
        elif es_audio:
            self.text_chat.insert(tk.END, f"[{timestamp}] ", 'timestamp')
            if es_privado:
                self.text_chat.insert(tk.END, f"[PRIVADO] ", 'privado')
            self.text_chat.insert(tk.END, f"{usuario}: ", 'usuario')
            
            # Crear botón de reproducción
            btn_play = tk.Button(self.text_chat,
                                text=f"▶️ Audio ({duracion:.1f}s)",
                                font=("Arial", 9),
                                bg="#3498db",
                                fg="white",
                                relief='flat',
                                cursor="hand2",
                                command=lambda: self.reproducir_audio(audio_data))
            self.text_chat.window_create(tk.END, window=btn_play)
            self.text_chat.insert(tk.END, "\n")
        elif es_sticker:
            self.text_chat.insert(tk.END, f"[{timestamp}] ", 'timestamp')
            self.text_chat.insert(tk.END, f"{usuario}: ", 'usuario')
            self.text_chat.insert(tk.END, f"{contenido}\n", 'sticker')
        else:
            self.text_chat.insert(tk.END, f"[{timestamp}] ", 'timestamp')
            if es_privado:
                self.text_chat.insert(tk.END, f"[PRIVADO] ", 'privado')
            self.text_chat.insert(tk.END, f"{usuario}: ", 'usuario')
            self.text_chat.insert(tk.END, f"{contenido}\n")
        
        self.text_chat.configure(state='disabled')
        self.text_chat.see(tk.END)
    
    def enviar_mensaje_texto(self, event):
        """Enviar mensaje de texto"""
        if event and event.state & 0x1:
            return
        
        contenido = self.text_input.get('1.0', tk.END).strip()
        if contenido and self.conectado:
            if self.chat_privado_abierto:
                self.enviar_mensaje({
                    'tipo': 'mensaje_privado',
                    'destinatario': self.chat_privado_abierto,
                    'contenido': contenido
                })
            else:
                self.enviar_mensaje({
                    'tipo': 'mensaje',
                    'contenido': contenido
                })
            self.text_input.delete('1.0', tk.END)
        
        return 'break'
    
    def enviar_emoji(self, emoji):
        """Enviar emoji"""
        if self.conectado:
            if self.chat_privado_abierto:
                self.enviar_mensaje({
                    'tipo': 'emoji_privado',
                    'destinatario': self.chat_privado_abierto,
                    'emoji': emoji
                })
            else:
                self.enviar_mensaje({
                    'tipo': 'emoji',
                    'emoji': emoji
                })
    
    def enviar_sticker(self, sticker):
        """Enviar sticker (solo en salas)"""
        if self.conectado and not self.chat_privado_abierto:
            self.enviar_mensaje({
                'tipo': 'sticker',
                'sticker': sticker
            })
    
    def cambiar_sala(self, event):
        """Cambiar de sala"""
        if not self.interfaz_lista:
            return
        
        # Si hay chat privado abierto, cerrarlo
        if self.chat_privado_abierto:
            self.chat_privado_abierto = None
            self.actualizar_botones_extra()
            
        seleccion = self.listbox_salas.curselection()
        if seleccion:
            sala = self.listbox_salas.get(seleccion[0])
            if sala != self.sala_actual:
                self.enviar_mensaje({
                    'tipo': 'cambiar_sala',
                    'sala': sala
                })
                self.sala_actual = sala
                if self.lbl_sala:
                    self.lbl_sala.config(text=f"🏠 Sala: {sala}")
                if self.text_chat:
                    self.text_chat.configure(state='normal')
                    self.text_chat.delete('1.0', tk.END)
                    self.text_chat.configure(state='disabled')
    
    def crear_sala(self):
        """Crear nueva sala"""
        nombre_sala = simpledialog.askstring("Nueva Sala", "Nombre de la sala:")
        if nombre_sala and nombre_sala.strip():
            # Cerrar chat privado si está abierto
            if self.chat_privado_abierto:
                self.chat_privado_abierto = None
                self.actualizar_botones_extra()
            
            self.enviar_mensaje({
                'tipo': 'cambiar_sala',
                'sala': nombre_sala.strip()
            })
    
    def enviar_mensaje(self, mensaje):
        """Enviar mensaje al servidor con newline al final"""
        try:
            # Agregar newline como delimitador
            data = json.dumps(mensaje) + '\n'
            self.socket.send(data.encode('utf-8'))
        except Exception as e:
            print(f"Error al enviar mensaje: {str(e)}")
            messagebox.showerror("Error", f"Error al enviar mensaje: {str(e)}")
            self.desconectar()
    
    def recibir_mensajes(self):
        """Thread para recibir mensajes del servidor"""
        buffer = ""
        while self.conectado:
            try:
                # Recibir en chunks más grandes para audio
                data = self.socket.recv(65536).decode('utf-8')
                if not data:
                    break
                
                buffer += data
                
                # Procesar mensajes completos separados por newline
                while '\n' in buffer:
                    linea, buffer = buffer.split('\n', 1)
                    if linea.strip():
                        try:
                            mensaje = json.loads(linea)
                            self.procesar_mensaje(mensaje)
                        except json.JSONDecodeError as e:
                            print(f"Error JSON: {e}")
                            continue
                        
            except Exception as e:
                if self.conectado:
                    print(f"Error recibiendo mensajes: {e}")
                break
        
        if self.conectado:
            self.desconectar()
    
    def procesar_mensaje(self, mensaje):
        """Procesar mensajes del servidor"""
        tipo = mensaje.get('tipo')
        
        if tipo == 'salas':
            self.actualizar_lista_salas(mensaje['salas'])
        
        elif tipo == 'usuarios':
            self.actualizar_lista_usuarios(mensaje['usuarios'])
        
        elif tipo == 'usuarios_globales':
            print(f"[DEBUG] Recibida lista de usuarios globales: {mensaje['usuarios']}")
            self.actualizar_lista_usuarios_globales(mensaje['usuarios'])
        
        elif tipo == 'historial':
            for msg in mensaje['mensajes']:
                self.mostrar_mensaje_historial(msg)
        
        elif tipo == 'historial_privado':
            for msg in mensaje['mensajes']:
                self.mostrar_mensaje_historial(msg, es_privado=True)
        
        elif tipo == 'mensaje':
            self.agregar_mensaje_chat(
                mensaje['usuario'],
                mensaje['contenido'],
                mensaje['timestamp']
            )
        
        elif tipo == 'mensaje_privado':
            # Mostrar si estamos en el chat privado correcto (tanto recibidos como enviados)
            remitente = mensaje['remitente']
            if self.chat_privado_abierto == remitente:
                # Es un mensaje que recibimos del otro usuario
                self.agregar_mensaje_chat(
                    remitente,
                    mensaje['contenido'],
                    mensaje['timestamp'],
                    es_privado=True
                )
        
        elif tipo == 'mensaje_privado_eco':
            # Eco de nuestro propio mensaje enviado
            destinatario = mensaje.get('destinatario')
            if self.chat_privado_abierto == destinatario:
                self.agregar_mensaje_chat(
                    self.nombre_usuario,
                    mensaje['contenido'],
                    mensaje['timestamp'],
                    es_privado=True
                )
        
        elif tipo == 'sticker':
            self.agregar_mensaje_chat(
                mensaje['usuario'],
                mensaje['sticker'],
                mensaje['timestamp'],
                es_sticker=True
            )
        
        elif tipo == 'audio':
            self.agregar_mensaje_chat(
                mensaje['usuario'],
                "",
                mensaje['timestamp'],
                es_audio=True,
                audio_data=mensaje['audio_data'],
                duracion=mensaje['duracion']
            )
        
        elif tipo == 'audio_privado':
            # Mostrar si estamos en el chat privado correcto
            remitente = mensaje['remitente']
            if self.chat_privado_abierto == remitente:
                self.agregar_mensaje_chat(
                    remitente,
                    "",
                    mensaje['timestamp'],
                    es_audio=True,
                    es_privado=True,
                    audio_data=mensaje['audio_data'],
                    duracion=mensaje['duracion']
                )
        
        elif tipo == 'audio_privado_eco':
            # Eco de nuestro propio audio enviado
            destinatario = mensaje.get('destinatario')
            if self.chat_privado_abierto == destinatario:
                self.agregar_mensaje_chat(
                    self.nombre_usuario,
                    "",
                    mensaje['timestamp'],
                    es_audio=True,
                    es_privado=True,
                    audio_data=mensaje['audio_data'],
                    duracion=mensaje['duracion']
                )
        
        elif tipo == 'sistema':
            self.agregar_mensaje_chat(
                "",
                mensaje['mensaje'],
                mensaje['timestamp'],
                es_sistema=True
            )
    
    def mostrar_mensaje_historial(self, msg, es_privado=False):
        """Mostrar mensaje del historial"""
        if msg['tipo'] == 'mensaje':
            self.agregar_mensaje_chat(
                msg['usuario'],
                msg['contenido'],
                msg['timestamp'],
                es_privado=es_privado
            )
        elif msg['tipo'] == 'sticker':
            self.agregar_mensaje_chat(
                msg['usuario'],
                msg['sticker'],
                msg['timestamp'],
                es_sticker=True
            )
        elif msg['tipo'] == 'audio':
            self.agregar_mensaje_chat(
                msg['usuario'],
                "",
                msg['timestamp'],
                es_audio=True,
                es_privado=es_privado,
                audio_data=msg.get('audio_data'),
                duracion=msg.get('duracion', 0)
            )
    
    def actualizar_lista_salas(self, salas):
        """Actualizar lista de salas"""
        if not self.listbox_salas:
            return
        
        self.listbox_salas.delete(0, tk.END)
        for sala in salas:
            self.listbox_salas.insert(tk.END, sala)
    
    def actualizar_lista_usuarios(self, usuarios):
        """Actualizar lista de usuarios en sala actual"""
        if not self.listbox_usuarios:
            return
        
        self.listbox_usuarios.delete(0, tk.END)
        for usuario in usuarios:
            prefijo = "• "
            if usuario == self.nombre_usuario:
                prefijo = "🟢 "
            self.listbox_usuarios.insert(tk.END, f"{prefijo}{usuario}")
    
    def actualizar_lista_usuarios_globales(self, usuarios):
        """Actualizar lista de todos los usuarios conectados"""
        if not self.listbox_usuarios_globales:
            return
        
        print(f"[DEBUG] Actualizando lista global con: {usuarios}")
        self.usuarios_globales = usuarios
        
        # Usar after para actualizar en el hilo principal de Tkinter
        self.root.after(0, self._actualizar_listbox_globales, usuarios)
    
    def _actualizar_listbox_globales(self, usuarios):
        """Actualizar el listbox en el hilo principal"""
        if not self.listbox_usuarios_globales:
            return
            
        self.listbox_usuarios_globales.delete(0, tk.END)
        for usuario in usuarios:
            prefijo = "🟢 " if usuario == self.nombre_usuario else "• "
            self.listbox_usuarios_globales.insert(tk.END, f"{prefijo}{usuario}")
        
        print(f"[DEBUG] Lista global actualizada con {len(usuarios)} usuarios")
    
    def desconectar(self):
        """Desconectar del servidor"""
        self.conectado = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        self.root.quit()
    
    def ejecutar(self):
        """Ejecutar aplicación"""
        self.root.mainloop()

if __name__ == "__main__":
    cliente = ClienteChat()
    cliente.ejecutar()