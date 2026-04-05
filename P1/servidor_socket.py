import socket
import threading
import json
from decimal import Decimal
from modelos_dynamodb import AlmacenDynamoDB, ServicioProductos, ServicioCarrito, ServicioOrdenes

class ServidorTienda:
    def __init__(self, host='localhost', puerto=12345):
        self.host = host
        self.puerto = puerto
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        print("Inicializando conexión a DynamoDB Local...")
        self.almacen_db = AlmacenDynamoDB()
        self.almacen_db.crear_tablas()
        
        self.servicio_productos = ServicioProductos(self.almacen_db)
        self.servicio_carrito = ServicioCarrito(self.almacen_db)
        self.servicio_ordenes = ServicioOrdenes(self.almacen_db)
        
        print(f"Servidor iniciado en {host}:{puerto}")
        
    def iniciar_servidor(self):
        """Iniciar el servidor"""
        try:
            self.socket.bind((self.host, self.puerto))
            self.socket.listen(5)
            print(f"Servidor escuchando en {self.host}:{self.puerto}")
            
            while True:
                socket_cliente, direccion_cliente = self.socket.accept()
                print(f"Nueva conexión desde {direccion_cliente}")
                
                # Crear un hilo para cada cliente
                hilo_cliente = threading.Thread(
                    target=self.manejar_cliente,
                    args=(socket_cliente, direccion_cliente)
                )
                hilo_cliente.daemon = True
                hilo_cliente.start()
                
        except KeyboardInterrupt:
            print("\nCerrando servidor...")
        except Exception as e:
            print(f"Error en el servidor: {e}")
        finally:
            self.socket.close()
    
    def manejar_cliente(self, socket_cliente, direccion_cliente):
        """Manejar las comunicaciones con un cliente específico"""
        try:
            # Enviar mensaje de bienvenida
            msg_bienvenida = {
                'type': 'welcome',
                'message': '¡Bienvenido a la Tienda en Línea!',
                'menu': self.obtener_opciones_menu()
            }
            self.enviar_mensaje(socket_cliente, msg_bienvenida)
            
            while True:
                # Recibir mensaje del cliente
                datos = socket_cliente.recv(4096)
                if not datos:
                    break
                    
                try:
                    peticion = json.loads(datos.decode('utf-8'))
                    respuesta = self.procesar_peticion(peticion)
                    self.enviar_mensaje(socket_cliente, respuesta)
                    
                except json.JSONDecodeError:
                    respuesta_error = {
                        'type': 'error',
                        'message': 'Formato de mensaje inválido'
                    }
                    self.enviar_mensaje(socket_cliente, respuesta_error)
                    
        except ConnectionResetError:
            print(f"Cliente {direccion_cliente} se desconectó")
        except Exception as e:
            print(f"Error manejando cliente {direccion_cliente}: {e}")
        finally:
            socket_cliente.close()
    
    def enviar_mensaje(self, socket_cliente, mensaje):
        """Enviar mensaje JSON al cliente"""
        try:
            # Convertir Decimals a float para serialización JSON
            texto_mensaje = json.dumps(mensaje, default=self.convertir_decimal, ensure_ascii=False)
            socket_cliente.send(texto_mensaje.encode('utf-8'))
        except Exception as e:
            print(f"Error enviando mensaje: {e}")
    
    def convertir_decimal(self, obj):
        """Convertir Decimal a float para JSON"""
        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError
    
    def obtener_opciones_menu(self):
        """Obtener opciones del menú"""
        return [
            "1. Buscar artículos por nombre",
            "2. Buscar artículos por marca", 
            "3. Listar artículos por tipo",
            "4. Agregar artículo al carrito",
            "5. Ver contenido del carrito",
            "6. Editar carrito",
            "7. Finalizar compra",
            "8. Ver historial de órdenes",
            "9. Salir"
        ]
    
    def procesar_peticion(self, peticion):
        """Procesar solicitud del cliente"""
        accion = peticion.get('action')
        id_usuario = peticion.get('user_id', 'default_user')
        
        try:
            if accion == 'search_by_name':
                return self.manejar_busqueda_nombre(peticion.get('name', ''))
                
            elif accion == 'search_by_brand':
                return self.manejar_busqueda_marca(peticion.get('brand', ''))
                
            elif accion == 'list_by_type':
                return self.manejar_listado_tipo(peticion.get('type', ''))
                
            elif accion == 'add_to_cart':
                return self.manejar_agregar_carrito(
                    id_usuario, 
                    peticion.get('product_id', ''), 
                    peticion.get('quantity', 1)
                )
            
            elif accion == 'update_cart_item':
                return self.manejar_actualizar_item_carrito(
                    id_usuario,
                    peticion.get('product_id', ''),
                    peticion.get('quantity', 0)
                )
            
            elif accion == 'remove_from_cart':
                return self.manejar_quitar_del_carrito(
                    id_usuario,
                    peticion.get('product_id', '')
                )
                
            elif accion == 'view_cart':
                return self.manejar_ver_carrito(id_usuario)
                
            elif accion == 'finalize_purchase':
                return self.manejar_finalizar_compra(id_usuario)
                
            elif accion == 'view_orders':
                return self.manejar_ver_ordenes(id_usuario)
                
            elif accion == 'get_menu':
                return {
                    'type': 'menu',
                    'options': self.obtener_opciones_menu()
                }
                
            else:
                return {
                    'type': 'error',
                    'message': f'Acción desconocida: {accion}'
                }
                
        except Exception as e:
            return {
                'type': 'error',
                'message': f'Error procesando solicitud: {str(e)}'
            }
    
    def manejar_busqueda_nombre(self, nombre):
        """Manejar búsqueda por nombre"""
        if not nombre.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar un nombre para buscar'
            }
            
        productos = self.servicio_productos.buscar_por_nombre(nombre)
        return {
            'type': 'search_results',
            'message': f'Productos encontrados con "{nombre}":',
            'products': productos,
            'count': len(productos)
        }
    
    def manejar_busqueda_marca(self, marca):
        """Manejar búsqueda por marca"""
        if not marca.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar una marca para buscar'
            }
            
        productos = self.servicio_productos.buscar_por_marca(marca)
        return {
            'type': 'search_results',
            'message': f'Productos de la marca "{marca}":',
            'products': productos,
            'count': len(productos)
        }
    
    def manejar_listado_tipo(self, tipo_producto):
        """Manejar listado por tipo"""
        if not tipo_producto.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar un tipo para listar'
            }
            
        productos = self.servicio_productos.listar_por_tipo(tipo_producto)
        return {
            'type': 'search_results',
            'message': f'Productos del tipo "{tipo_producto}":',
            'products': productos,
            'count': len(productos)
        }
    
    def manejar_agregar_carrito(self, id_usuario, id_producto, cantidad):
        """Manejar agregar al carrito"""
        if not id_producto.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar un ID de producto'
            }
            
        if cantidad <= 0:
            return {
                'type': 'error',
                'message': 'La cantidad debe ser mayor a 0'
            }
            
        # Verificar que el producto existe
        producto = self.servicio_productos.obtener_producto(id_producto)
        if not producto:
            return {
                'type': 'error',
                'message': f'Producto {id_producto} no encontrado'
            }
            
        # Verificar stock
        if producto['stock'] < cantidad:
            return {
                'type': 'error',
                'message': f'Stock insuficiente. Disponible: {producto["stock"]}'
            }
            
        exito = self.servicio_carrito.agregar_al_carrito(id_usuario, id_producto, cantidad)
        
        if exito:
            return {
                'type': 'success',
                'message': f'Agregado al carrito: {producto["name"]} x{cantidad}'
            }
        else:
            return {
                'type': 'error',
                'message': 'Error agregando producto al carrito'
            }
    
    def manejar_actualizar_item_carrito(self, id_usuario, id_producto, cantidad):
        """Manejar actualización de cantidad en el carrito"""
        if not id_producto.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar un ID de producto'
            }
        
        if cantidad < 0:
            return {
                'type': 'error',
                'message': 'La cantidad no puede ser negativa'
            }
        
        # Si cantidad es 0, eliminar el producto
        if cantidad == 0:
            exito = self.servicio_carrito.eliminar_del_carrito(id_usuario, id_producto)
            if exito:
                return {
                    'type': 'success',
                    'message': 'Producto eliminado del carrito'
                }
            else:
                return {
                    'type': 'error',
                    'message': 'Error eliminando producto del carrito'
                }
        
        # Actualizar cantidad
        exito = self.servicio_carrito.actualizar_item_carrito(id_usuario, id_producto, cantidad)
        
        if exito:
            return {
                'type': 'success',
                'message': f'Cantidad actualizada a {cantidad}'
            }
        else:
            return {
                'type': 'error',
                'message': 'Error actualizando cantidad en el carrito'
            }
    
    def manejar_quitar_del_carrito(self, id_usuario, id_producto):
        """Manejar eliminación de producto del carrito"""
        if not id_producto.strip():
            return {
                'type': 'error',
                'message': 'Debe proporcionar un ID de producto'
            }
        
        exito = self.servicio_carrito.eliminar_del_carrito(id_usuario, id_producto)
        
        if exito:
            return {
                'type': 'success',
                'message': 'Producto eliminado del carrito'
            }
        else:
            return {
                'type': 'error',
                'message': 'Producto no encontrado en el carrito'
            }
    
    def manejar_ver_carrito(self, id_usuario):
        """Manejar ver carrito"""
        carrito = self.servicio_carrito.obtener_carrito(id_usuario)
        
        if not carrito or not carrito.get('items'):
            return {
                'type': 'cart_empty',
                'message': 'Tu carrito está vacío'
            }
            
        return {
            'type': 'cart_content',
            'message': 'Contenido de tu carrito:',
            'cart': carrito
        }
    
    def manejar_finalizar_compra(self, id_usuario):
        """Manejar finalizar compra"""
        resultado = self.servicio_ordenes.finalizar_compra(id_usuario)
        
        if resultado['success']:
            return {
                'type': 'purchase_completed',
                'message': '¡Compra finalizada exitosamente! Stock actualizado.',
                'order_id': resultado['order_id']
            }
        else:
            return {
                'type': 'error',
                'message': f'Error finalizando la compra: {resultado["error"]}'
            }
    
    def manejar_ver_ordenes(self, id_usuario):
        """Manejar ver historial de órdenes"""
        resumen = self.servicio_ordenes.obtener_resumen_ordenes(id_usuario)
        
        if resumen['total_orders'] == 0:
            return {
                'type': 'no_orders',
                'message': 'No tienes órdenes registradas aún.'
            }
        
        return {
            'type': 'order_history',
            'message': 'Historial de tus compras:',
            'summary': {
                'total_orders': resumen['total_orders'],
                'total_spent': resumen['total_spent']
            },
            'orders': resumen['orders']
        }

if __name__ == "__main__":
    servidor = ServidorTienda()
    servidor.iniciar_servidor()