#!/usr/bin/env python3
"""
Script de configuración para la Tienda en Línea con DynamoDB Local
Autor: Asistente AI
Fecha: 2025
"""

import subprocess
import sys
import os
import time

def check_python_version():
    """Verificar que la versión de Python sea compatible"""
    if sys.version_info < (3, 7):
        print("❌ Se requiere Python 3.7 o superior")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detectado")
    return True

def install_requirements():
    """Instalar dependencias de Python"""
    print("\n📦 Instalando dependencias de Python...")
    
    requirements = [
        'boto3>=1.26.0',
        'botocore>=1.29.0'
    ]
    
    for requirement in requirements:
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', requirement])
            print(f"✅ {requirement} instalado exitosamente")
        except subprocess.CalledProcessError:
            print(f"❌ Error instalando {requirement}")
            return False
    
    return True

def check_docker():
    """Verificar si Docker está disponible"""
    try:
        subprocess.run(['docker', '--version'], capture_output=True, check=True)
        print("✅ Docker está disponible")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Docker no está disponible")
        return False

def start_dynamodb_local():
    """Iniciar DynamoDB Local usando Docker"""
    print("\n🚀 Iniciando DynamoDB Local...")
    
    try:
        # Verificar si ya está ejecutándose
        result = subprocess.run(
            ['docker', 'ps', '--filter', 'name=dynamodb-local', '--format', '{{.Names}}'],
            capture_output=True, text=True
        )
        
        if 'dynamodb-local' in result.stdout:
            print("✅ DynamoDB Local ya está ejecutándose")
            return True
        
        # Iniciar contenedor
        subprocess.run([
            'docker', 'run', '-d',
            '--name', 'dynamodb-local',
            '-p', '8000:8000',
            'amazon/dynamodb-local'
        ], check=True)
        
        print("✅ DynamoDB Local iniciado exitosamente")
        print("🌐 Disponible en: http://localhost:8000")
        print("🔧 Web Shell: http://localhost:8000/shell/")
        
        # Esperar un momento para que se inicie completamente
        print("⏳ Esperando a que DynamoDB Local se inicie completamente...")
        time.sleep(5)
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error iniciando DynamoDB Local: {e}")
        return False

def test_dynamodb_connection():
    """Probar la conexión a DynamoDB Local"""
    print("\n🔍 Probando conexión a DynamoDB Local...")
    
    try:
        import boto3
        from botocore.exceptions import ClientError
        
        # Crear cliente de prueba
        client = boto3.client(
            'dynamodb',
            endpoint_url='http://localhost:8000',
            region_name='us-east-1',
            aws_access_key_id='fake',
            aws_secret_access_key='fake'
        )
        
        # Intentar listar tablas
        client.list_tables()
        print("✅ Conexión a DynamoDB Local exitosa")
        return True
        
    except Exception as e:
        print(f"❌ Error conectando a DynamoDB Local: {e}")
        return False

def create_project_structure():
    """Crear estructura de carpetas del proyecto"""
    print("\n📁 Creando estructura del proyecto...")
    
    directories = [
        'config',
        'models',
        'services',
        'logs'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Directorio '{directory}' creado")
    
    return True

def generate_requirements_file():
    """Generar archivo requirements.txt"""
    requirements_content = """boto3>=1.26.0
botocore>=1.29.0
"""
    
    with open('requirements.txt', 'w') as f:
        f.write(requirements_content)
    
    print("✅ Archivo requirements.txt generado")

def show_next_steps():
    """Mostrar los siguientes pasos"""
    print("\n" + "="*70)
    print("                    ¡CONFIGURACIÓN COMPLETADA!")
    print("="*70)
    print("\n📋 SIGUIENTES PASOS:")
    print("\n1. INICIAR EL SERVIDOR:")
    print("   python socket_server.py")
    print("\n2. EN OTRA TERMINAL, INICIAR EL CLIENTE:")
    print("   python socket_client.py")
    print("\n3. COMANDOS ÚTILES DE DOCKER:")
    print("   • Ver contenedores: docker ps")
    print("   • Parar DynamoDB: docker stop dynamodb-local")
    print("   • Reiniciar DynamoDB: docker start dynamodb-local")
    print("   • Ver logs: docker logs dynamodb-local")
    print("\n4. INTERFACES WEB:")
    print("   • DynamoDB Shell: http://localhost:8000/shell/")
    print("   • Health Check: http://localhost:8000/")
    print("\n5. ESTRUCTURA DEL PROYECTO:")
    print("   tienda-online/")
    print("   ├── dynamodb_models.py    # Modelos y servicios de BD")
    print("   ├── socket_server.py      # Servidor con sockets")
    print("   ├── socket_client.py      # Cliente con interfaz de menú")
    print("   ├── setup.py              # Este script de configuración")
    print("   ├── requirements.txt      # Dependencias Python")
    print("   └── logs/                 # Archivos de log")
    print("\n" + "="*70)

def main():
    """Función principal de configuración"""
    print("="*70)
    print("      CONFIGURACIÓN TIENDA EN LÍNEA - DYNAMODB LOCAL")
    print("="*70)
    
    steps = [
        ("Verificando versión de Python", check_python_version),
        ("Instalando dependencias", install_requirements),
        ("Verificando Docker", check_docker),
        ("Iniciando DynamoDB Local", start_dynamodb_local),
        ("Probando conexión DynamoDB", test_dynamodb_connection),
        ("Creando estructura del proyecto", create_project_structure),
        ("Generando requirements.txt", generate_requirements_file)
    ]
    
    for step_name, step_func in steps:
        print(f"\n🔄 {step_name}...")
        if not step_func():
            print(f"\n❌ FALLO EN: {step_name}")
            print("Por favor revisa los errores arriba y vuelve a ejecutar.")
            return False
    
    show_next_steps()
    return True

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Configuración interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
    
    print("\n👋 ¡Gracias por usar la Tienda en Línea!")