import socket
import struct
import time
import os
import sys


SERVER_HOST = '127.0.0.1'
SERVER_PORT = 5000
WINDOW_SIZE = 5  
PACKET_DATA_SIZE = 1024  
TIMEOUT = 0.5 

class GoBackNServer:
    def __init__(self, mp3_filepath):
        if not os.path.exists(mp3_filepath):
            print(f"❌ Error: Archivo no encontrado '{mp3_filepath}'")
            print(f"   Ruta buscada: {os.path.abspath(mp3_filepath)}")
            sys.exit(1)
            
        self.mp3_filepath = mp3_filepath
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind((SERVER_HOST, SERVER_PORT))
        self.socket.settimeout(TIMEOUT)
        
     
        print("📂 Leyendo archivo MP3...")
        with open(mp3_filepath, 'rb') as f:
            self.audio_data = f.read()
        
        self.total_packets = (len(self.audio_data) + PACKET_DATA_SIZE - 1) // PACKET_DATA_SIZE
        print(f"📄 Archivo: {mp3_filepath}")
        print(f"📦 Tamaño: {len(self.audio_data):,} bytes")
        print(f"📊 Total de paquetes: {self.total_packets}")
    
    def create_packet(self, packet_number):
        """
        Crea un paquete con la estructura:
        - Nombre archivo (50 bytes)
        - No. paquete (4 bytes)
        - Total paquetes (4 bytes)
        - Tamaño datos (4 bytes)
        - Datos (variable)
        """
        start_index = packet_number * PACKET_DATA_SIZE
        end_index = min(start_index + PACKET_DATA_SIZE, len(self.audio_data))
        data = self.audio_data[start_index:end_index]
        
        filename = os.path.basename(self.mp3_filepath).encode('utf-8')[:50].ljust(50, b'\x00')
        header = struct.pack('!III', packet_number, self.total_packets, len(data))
        
        return filename + header + data
    
    def send_packets(self):
        """Implementa el protocolo Go-Back-N"""
        base_sequence = 0 
        next_sequence = 0 
        client_address = None
        
        print("\n🔄 Esperando cliente...")
        print("   (Asegúrate de ejecutar el cliente en otra terminal)\n")
        
        
        self.socket.settimeout(None)  
        _, client_address = self.socket.recvfrom(1024) # Espera el primer mensaje 'START' del cliente
        print(f"✅ Cliente conectado: {client_address}\n")
        self.socket.settimeout(TIMEOUT) 
        
        while base_sequence < self.total_packets:
    
            # Enviar paquetes dentro de la ventana
            while next_sequence < base_sequence + WINDOW_SIZE and next_sequence < self.total_packets:
                packet = self.create_packet(next_sequence)
                self.socket.sendto(packet, client_address)
                print(f"📤 Enviado paquete {next_sequence}/{self.total_packets-1}")
                next_sequence += 1
                time.sleep(0.001) 
            
            # Esperar ACK
            try:
                ack_data, _ = self.socket.recvfrom(1024)
                ack_number = struct.unpack('!I', ack_data)[0]
                
                print(f"✓ ACK {ack_number} recibido")
                
                if ack_number >= base_sequence:
                    # Mover la base al paquete que sigue al ACK recibido
                    base_sequence = ack_number + 1
                    
            except socket.timeout:
                # Timeout: retroceder N (reenviar desde base)
                print(f"⏱️  TIMEOUT! Retrocediendo a paquete {base_sequence}")
                next_sequence = base_sequence
                time.sleep(0.1)
        

        print("\n📡 Enviando señal de finalización...")
        # Paquete de finalización: nombre de archivo 'FIN', total_packets, total_packets, 0 (tamaño datos)
        fin_packet = struct.pack('!50sIII', b'FIN'.ljust(50, b'\x00'), 
                                 self.total_packets, self.total_packets, 0)
        for _ in range(3):
            self.socket.sendto(fin_packet, client_address)
            time.sleep(0.1)
        
        print("\n🎉 ¡Transmisión completada exitosamente!")
    
    def start(self):
        try:
            self.send_packets()
        except KeyboardInterrupt:
            print("\n\n⛔ Servidor detenido por el usuario.")
        finally:
            self.socket.close()

if __name__ == "__main__":
    print("="*60)
    print(" 🎵 SERVIDOR GO-BACK-N - TRANSMISIÓN DE AUDIO MP3 🎵")
    print("="*60)
    
    mp3_files = [f for f in os.listdir('.') if f.endswith('.mp3')]
    
    if not mp3_files:
        print("\n❌ No se encontraron archivos MP3 en el directorio actual")
        print(f"   Directorio: {os.getcwd()}")
        print("\n💡 Solución:")
        print("   1. Coloca un archivo MP3 en este directorio")
        print("   2. O especifica la ruta completa del archivo\n")
        mp3_filepath = input("Ingresa la ruta del archivo MP3: ").strip().strip('"')
    else:
        print(f"\n📁 Archivos MP3 encontrados:")
        for i, f in enumerate(mp3_files, 1):
            size = os.path.getsize(f) / (1024*1024)
            print(f"   {i}. {f} ({size:.2f} MB)")
        
        if len(mp3_files) == 1:
            mp3_filepath = mp3_files[0]
            print(f"\n✓ Usando: {mp3_filepath}")
        else:
            choice = input(f"\nSelecciona un archivo (1-{len(mp3_files)}): ")
            try:
                mp3_filepath = mp3_files[int(choice)-1]
            except:
                mp3_filepath = mp3_files[0]
    
    print("\n" + "="*60 + "\n")
    
    server = GoBackNServer(mp3_filepath)
    server.start()