import socket
import os
import pickle
import time

class ServidorUDP:
    def __init__(self, host='localhost', puerto=5000):
        self.host = host
        self.puerto = puerto
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.buffer_size = 1024
        
    def iniciar(self):
        """Inicia el servidor y espera recibir archivos"""
        self.socket.bind((self.host, self.puerto))
        print(f"Servidor UDP iniciado en {self.host}:{self.puerto}")
        print("Esperando archivos...\n")
        
        while True:
            try:
                self.recibir_archivo()
            except KeyboardInterrupt:
                print("\nServidor detenido")
                break
            except Exception as e:
                print(f"Error: {e}")
        
        self.socket.close()
    
    def recibir_archivo(self):
        """Recibe un archivo completo del cliente"""
        # Esperar mensaje de inicio con metadata
        data, cliente_addr = self.socket.recvfrom(self.buffer_size)
        mensaje = pickle.loads(data)
        
        if mensaje['tipo'] != 'inicio':
            return
        
        nombre_archivo = mensaje['nombre_archivo']
        total_paquetes = mensaje['total_paquetes']
        
        print(f"Recibiendo archivo: {nombre_archivo}")
        print(f"Total de paquetes: {total_paquetes}")
        
        # Enviar ACK de inicio
        self.socket.sendto(pickle.dumps({'tipo': 'ack_inicio'}), cliente_addr)
        
        # Recibir paquetes de datos
        paquetes_recibidos = {}
        carpeta_destino = 'archivos_recibidos'
        
        if not os.path.exists(carpeta_destino):
            os.makedirs(carpeta_destino)
        
        while len(paquetes_recibidos) < total_paquetes:
            data, addr = self.socket.recvfrom(self.buffer_size)
            paquete = pickle.loads(data)
            
            if paquete['tipo'] == 'datos':
                num_paquete = paquete['num_paquete']
                paquetes_recibidos[num_paquete] = paquete['datos']
                
                # Enviar ACK
                ack = {
                    'tipo': 'ack',
                    'num_paquete': num_paquete
                }
                self.socket.sendto(pickle.dumps(ack), addr)
                
                # Mostrar progreso
                progreso = (len(paquetes_recibidos) / total_paquetes) * 100
                print(f"Progreso: {progreso:.1f}% ({len(paquetes_recibidos)}/{total_paquetes})", end='\r')
        
        # Guardar archivo
        ruta_completa = os.path.join(carpeta_destino, nombre_archivo)
        with open(ruta_completa, 'wb') as f:
            for i in range(total_paquetes):
                f.write(paquetes_recibidos[i])
        
        print(f"\n✓ Archivo '{nombre_archivo}' recibido exitosamente!")
        print(f"Guardado en: {ruta_completa}\n")
        print("Esperando más archivos...\n")

if __name__ == '__main__':
    servidor = ServidorUDP()
    servidor.iniciar()