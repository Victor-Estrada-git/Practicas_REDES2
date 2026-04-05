import socket
import os
import pickle
import threading
import time

class MonitorTransmision:
    """Monitor para controlar el estado de la transmisión"""
    def __init__(self):
        self.lock = threading.Lock()
        self.condicion = threading.Condition(self.lock)
        self.transmitiendo = True
        self.detener = False
    
    def puede_transmitir(self):
        """Verifica si se puede transmitir y espera si está pausado"""
        with self.condicion:
            while not self.transmitiendo and not self.detener:
                self.condicion.wait()
            return not self.detener
    
    def pausar(self):
        """Pausa la transmisión"""
        with self.lock:
            if not self.detener:
                self.transmitiendo = False
                return True
            return False
    
    def reanudar(self):
        """Reanuda la transmisión"""
        with self.condicion:
            self.transmitiendo = True
            self.condicion.notify()
    
    def detener_transmision(self):
        """Detiene completamente la transmisión"""
        with self.condicion:
            self.detener = True
            self.transmitiendo = True
            self.condicion.notify()
    
    def esta_detenido(self):
        """Verifica si la transmisión fue detenida"""
        with self.lock:
            return self.detener


class ClienteUDP:
    def __init__(self, host='localhost', puerto=5000):
        self.host = host
        self.puerto = puerto
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(2)
        self.buffer_size = 1024
        self.monitor = MonitorTransmision()
        self.hilo_transmision = None
        self.archivo_actual = None
        
    def dividir_archivo(self, ruta_archivo):
        """Divide el archivo en paquetes"""
        paquetes = []
        tamaño_datos = self.buffer_size - 200  # Espacio para metadata
        
        with open(ruta_archivo, 'rb') as f:
            while True:
                datos = f.read(tamaño_datos)
                if not datos:
                    break
                paquetes.append(datos)
        
        return paquetes
    
    def enviar_archivo(self, ruta_archivo):
        """Envía un archivo al servidor (ejecutado en hilo separado)"""
        try:
            if not os.path.exists(ruta_archivo):
                print(f"Error: El archivo '{ruta_archivo}' no existe")
                return
            
            nombre_archivo = os.path.basename(ruta_archivo)
            print(f"\nPreparando envío de: {nombre_archivo}")
            
            # Dividir archivo en paquetes
            paquetes = self.dividir_archivo(ruta_archivo)
            total_paquetes = len(paquetes)
            
            print(f"Total de paquetes: {total_paquetes}")
            print("Iniciando transmisión...\n")
            
            # Enviar mensaje de inicio
            mensaje_inicio = {
                'tipo': 'inicio',
                'nombre_archivo': nombre_archivo,
                'total_paquetes': total_paquetes
            }
            
            # Esperar ACK de inicio
            ack_recibido = False
            intentos = 0
            while not ack_recibido and intentos < 5:
                self.socket.sendto(pickle.dumps(mensaje_inicio), (self.host, self.puerto))
                try:
                    data, _ = self.socket.recvfrom(self.buffer_size)
                    respuesta = pickle.loads(data)
                    if respuesta['tipo'] == 'ack_inicio':
                        ack_recibido = True
                except socket.timeout:
                    intentos += 1
            
            if not ack_recibido:
                print("Error: No se pudo conectar con el servidor")
                return
            
            # Enviar paquetes
            paquetes_enviados = 0
            
            for i, datos in enumerate(paquetes):
                # Verificar si puede transmitir (espera si está pausado)
                if not self.monitor.puede_transmitir():
                    print("\n✓ Transmisión detenida por el usuario")
                    break
                
                paquete = {
                    'tipo': 'datos',
                    'num_paquete': i,
                    'datos': datos
                }
                
                # Enviar paquete y esperar ACK
                ack_recibido = False
                intentos = 0
                
                while not ack_recibido and intentos < 5:
                    # Verificar nuevamente antes de reenviar
                    if not self.monitor.puede_transmitir():
                        print("\n✓ Transmisión detenida por el usuario")
                        return
                    
                    self.socket.sendto(pickle.dumps(paquete), (self.host, self.puerto))
                    
                    try:
                        data, _ = self.socket.recvfrom(self.buffer_size)
                        ack = pickle.loads(data)
                        if ack['tipo'] == 'ack' and ack['num_paquete'] == i:
                            ack_recibido = True
                            paquetes_enviados += 1
                    except socket.timeout:
                        intentos += 1
                
                # Mostrar progreso
                progreso = (paquetes_enviados / total_paquetes) * 100
                print(f"Progreso: {progreso:.1f}% ({paquetes_enviados}/{total_paquetes})", end='\r')
            
            if paquetes_enviados == total_paquetes:
                print(f"\n✓ Archivo '{nombre_archivo}' enviado exitosamente!")
            else:
                print(f"\n✗ Transmisión incompleta: {paquetes_enviados}/{total_paquetes} paquetes enviados")
                
        except Exception as e:
            print(f"\nError durante la transmisión: {e}")
    
    def iniciar_transmision(self, ruta_archivo):
        """Inicia la transmisión en un hilo separado"""
        self.archivo_actual = ruta_archivo
        self.monitor = MonitorTransmision()  # Reiniciar monitor
        self.hilo_transmision = threading.Thread(
            target=self.enviar_archivo,
            args=(ruta_archivo,)
        )
        self.hilo_transmision.start()
    
    def mostrar_menu(self):
        """Muestra el menú de control de transmisión"""
        print("\n" + "="*50)
        print("MENÚ DE CONTROL DE TRANSMISIÓN")
        print("="*50)
        print("1. Pausar transmisión")
        print("2. Reanudar transmisión")
        print("3. Detener transmisión")
        print("4. Enviar nuevo archivo")
        print("5. Salir")
        print("="*50)
    
    def ejecutar(self):
        """Ejecuta el cliente con menú interactivo"""
        print("Cliente UDP - Control de Transmisión de Archivos")
        print(f"Servidor: {self.host}:{self.puerto}\n")
        
        # Solicitar archivo inicial
        ruta_archivo = input("Ingrese la ruta del archivo a enviar: ").strip()
        
        if ruta_archivo and os.path.exists(ruta_archivo):
            self.iniciar_transmision(ruta_archivo)
        else:
            print("Archivo no encontrado. Inicie la transmisión desde el menú.")
        
        # Menú de control
        while True:
            self.mostrar_menu()
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == '1':
                if self.monitor.pausar():
                    print("⏸ Transmisión PAUSADA")
                else:
                    print("No hay transmisión activa o ya está detenida")
            
            elif opcion == '2':
                self.monitor.reanudar()
                print("▶ Transmisión REANUDADA")
            
            elif opcion == '3':
                self.monitor.detener_transmision()
                print("⏹ Transmisión DETENIDA")
                if self.hilo_transmision and self.hilo_transmision.is_alive():
                    self.hilo_transmision.join()
            
            elif opcion == '4':
                # Detener transmisión actual si existe
                if self.hilo_transmision and self.hilo_transmision.is_alive():
                    print("Deteniendo transmisión actual...")
                    self.monitor.detener_transmision()
                    self.hilo_transmision.join()
                
                # Solicitar nuevo archivo
                ruta_archivo = input("Ingrese la ruta del archivo: ").strip()
                if ruta_archivo and os.path.exists(ruta_archivo):
                    self.iniciar_transmision(ruta_archivo)
                else:
                    print("Archivo no encontrado")
            
            elif opcion == '5':
                print("Cerrando cliente...")
                if self.hilo_transmision and self.hilo_transmision.is_alive():
                    self.monitor.detener_transmision()
                    self.hilo_transmision.join()
                self.socket.close()
                break
            
            else:
                print("Opción no válida")


if __name__ == '__main__':
    cliente = ClienteUDP()
    cliente.ejecutar()