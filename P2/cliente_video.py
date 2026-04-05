import socket
import struct
import pygame
import tempfile
import os
import random
import sys
import time

# Configuración del cliente
SERVER_HOST = '127.0.0.1'
SERVER_PORT = 5000
LOSS_PROBABILITY = 0.05  # 5% de probabilidad de simular pérdida de ACK

class GoBackNClient:
    def __init__(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(2.0)
        self.expected_sequence = 0
        self.packets_data = {}
        self.total_packets = None
        self.filename = None
        
    def send_ack(self, sequence_number):
        """Envía un ACK para el número de secuencia dado"""
        # Simular pérdida de ACK para probar el protocolo
        if random.random() < LOSS_PROBABILITY:
            print(f"   [⚠️  SIMULACIÓN] ACK {sequence_number} perdido")
            return
        
        ack = struct.pack('!I', sequence_number)
        self.socket.sendto(ack, (SERVER_HOST, SERVER_PORT))
        print(f"📨 Enviado ACK {sequence_number}")
    
    def receive_packets(self):
        """Recibe paquetes del servidor usando Go-Back-N"""
        # Enviar solicitud inicial al servidor con reintentos
        print("🔗 Conectando al servidor...")
        
        for attempt in range(5):
            try:
                self.socket.sendto(b'START', (SERVER_HOST, SERVER_PORT))
                print(f"   Intento {attempt + 1}/5...")
                
                # Esperar primer paquete para confirmar conexión
                self.socket.settimeout(2.0)
                packet, _ = self.socket.recvfrom(2048)
                print("✅ Conexión establecida!\n")
                
                # Procesar el primer paquete
                filename = packet[:50].rstrip(b'\x00')
                if filename != b'FIN':
                    seq_num, total_packets, data_size = struct.unpack('!III', packet[50:62])
                    data = packet[62:62+data_size]
                    
                    self.filename = filename.decode('utf-8')
                    self.total_packets = total_packets
                    print(f"📄 Recibiendo archivo: {self.filename}")
                    print(f"📊 Total de paquetes: {self.total_packets}\n")
                    
                    if seq_num == 0:
                        self.packets_data[0] = data
                        self.expected_sequence = 1
                        self.send_ack(0)
                
                break
                
            except socket.timeout:
                if attempt == 4:
                    print("\n❌ No se pudo conectar al servidor")
                    print("   Verifica que el servidor esté ejecutándose\n")
                    return None
                time.sleep(1)
        
        packets_received = 1
        
        while True:
            try:
                packet, _ = self.socket.recvfrom(2048)
                
                # Parsear el paquete
                filename = packet[:50].rstrip(b'\x00')
                seq_num, total_packets, data_size = struct.unpack('!III', packet[50:62])
                data = packet[62:62+data_size]
                
                # Verificar si es paquete de finalización
                if filename == b'FIN':
                    print("\n✅ Recibida señal de finalización")
                    break
                
                if self.filename is None:
                    self.filename = filename.decode('utf-8')
                    print(f"📄 Recibiendo archivo: {self.filename}")
                
                if self.total_packets is None:
                    self.total_packets = total_packets
                    print(f"📊 Total de paquetes: {self.total_packets}\n")
                
                # Calcular progreso
                progress = (self.expected_sequence / self.total_packets) * 100 if self.total_packets > 0 else 0
                print(f"📥 Paquete {seq_num}/{total_packets-1} ({data_size} bytes) - Progreso: {progress:.1f}%")
                
                # Verificar si es el paquete esperado
                if seq_num == self.expected_sequence:
                    self.packets_data[seq_num] = data
                    self.expected_sequence += 1
                    packets_received += 1
                    # Enviar ACK
                    self.send_ack(seq_num)
                    
                    # Verificar si recibimos todos los paquetes
                    if self.expected_sequence == self.total_packets:
                        print(f"\n🎉 ¡Todos los paquetes recibidos! ({packets_received} paquetes)")
                        break
                        
                elif seq_num < self.expected_sequence:
                    # Paquete duplicado, reenviar ACK
                    print(f"   ⚠️  Paquete duplicado {seq_num}, reenviando ACK")
                    self.send_ack(seq_num)
                else:
                    # Paquete fuera de orden, enviar ACK del último paquete en orden
                    print(f"   ❌ Paquete fuera de orden {seq_num}, esperaba {self.expected_sequence}")
                    if self.expected_sequence > 0:
                        self.send_ack(self.expected_sequence - 1)
                    
            except socket.timeout:
                print("⏱️  Timeout esperando datos...")
                if self.expected_sequence > 0:
                    # Reenviar último ACK
                    self.send_ack(self.expected_sequence - 1)
                else:
                    # Reenviar solicitud inicial
                    self.socket.sendto(b'START', (SERVER_HOST, SERVER_PORT))
            except Exception as e:
                print(f"❌ Error: {e}")
                break
        
        return self.reconstruct_file()
    
    def reconstruct_file(self):
        """Reconstruye el archivo completo desde los paquetes"""
        if not self.packets_data or self.total_packets is None:
            return None
        
        print("\n🔧 Reconstruyendo archivo...")
        audio_data = b''
        missing_packets = []
        
        for i in range(self.total_packets):
            if i in self.packets_data:
                audio_data += self.packets_data[i]
            else:
                missing_packets.append(i)
        
        if missing_packets:
            print(f"❌ Advertencia: Faltan {len(missing_packets)} paquetes: {missing_packets[:10]}...")
            return None
        
        print(f"✅ Archivo reconstruido: {len(audio_data):,} bytes")
        return audio_data
    
    def play_audio(self, audio_data):
        """Reproduce el audio usando pygame"""
        if audio_data is None:
            print("❌ No hay datos de audio para reproducir")
            return
        
        # Crear archivo temporal
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
        temp_file.write(audio_data)
        temp_file.close()
        
        print(f"\n📁 Archivo temporal creado: {temp_file.name}")
        print("🎵 Iniciando reproducción...")
        
        try:
            # Inicializar pygame mixer
            pygame.mixer.init()
            pygame.mixer.music.load(temp_file.name)
            pygame.mixer.music.play()
            
            print("\n" + "="*60)
            print(" ♪♫ REPRODUCIENDO CANCIÓN ♫♪")
            print("="*60)
            print("\n💡 Presiona Ctrl+C para detener la reproducción\n")
            
            # Esperar hasta que termine la reproducción
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            
            print("\n✅ Reproducción finalizada.")
            
        except KeyboardInterrupt:
            print("\n\n⏹️  Reproducción detenida por el usuario.")
            pygame.mixer.music.stop()
        except Exception as e:
            print(f"❌ Error al reproducir audio: {e}")
            print("   Verifica que pygame esté instalado correctamente:")
            print("   pip install pygame")
        finally:
            try:
                pygame.mixer.quit()
            except:
                pass
            # Limpiar archivo temporal
            try:
                os.unlink(temp_file.name)
            except:
                pass
    
    def start(self):
        try:
            audio_data = self.receive_packets()
            
            if audio_data:
                print(f"\n{'='*60}")
                print(" ✅ RECEPCIÓN COMPLETADA EXITOSAMENTE")
                print(f"{'='*60}\n")
                
                self.play_audio(audio_data)
            else:
                print("\n❌ Error: No se pudo reconstruir el archivo completo")
                print("   Intenta ejecutar el cliente nuevamente\n")
                
        except KeyboardInterrupt:
            print("\n\n⛔ Cliente detenido por el usuario.")
        except Exception as e:
            print(f"\n❌ Error inesperado: {e}")
        finally:
            self.socket.close()

if __name__ == "__main__":
    print("="*60)
    print(" 🎵 CLIENTE GO-BACK-N - RECEPTOR DE AUDIO MP3 🎵")
    print("="*60)
    
    # Verificar que pygame esté instalado
    try:
        import pygame
        print("\n✅ pygame está instalado correctamente\n")
    except ImportError:
        print("\n❌ pygame no está instalado")
        print("   Instálalo con: pip install pygame\n")
        sys.exit(1)
    
    print("🔧 Configuración:")
    print(f"   Servidor: {SERVER_HOST}:{SERVER_PORT}")
    print(f"   Simulación de pérdida de ACK: {LOSS_PROBABILITY*100}%")
    print("\n" + "="*60 + "\n")
    
    client = GoBackNClient()
    client.start()