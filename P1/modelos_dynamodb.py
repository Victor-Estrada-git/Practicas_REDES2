import boto3
from decimal import Decimal
from botocore.exceptions import ClientError
from datetime import datetime
import uuid

class AlmacenDynamoDB:
    """Clase para manejar la conexión y operaciones con DynamoDB"""
    
    def __init__(self, url_endpoint='http://localhost:8000'):
        self.dynamodb = boto3.resource(
            'dynamodb',
            endpoint_url=url_endpoint,
            region_name='us-east-1',
            aws_access_key_id='fake',
            aws_secret_access_key='fake'
        )
        
        self.tabla_productos = None
        self.tabla_carritos = None
        self.tabla_ordenes = None
    
    def crear_tablas(self):
        """Verificar que las tablas existan"""
        try:
            self.tabla_productos = self.dynamodb.Table('Products')
            self.tabla_productos.load()
            print("✓ Tabla Products encontrada")
            self.tabla_carritos = self.dynamodb.Table('ShoppingCarts')
            self.tabla_carritos.load()
            print("✓ Tabla ShoppingCarts encontrada")
            
            self.tabla_ordenes = self.dynamodb.Table('Orders')
            self.tabla_ordenes.load()
            print("✓ Tabla Orders encontrada")
            
        except ClientError as e:
            print(f"Error: Una o más tablas no existen en DynamoDB")
            print(f"Por favor, crea las tablas usando NoSQL Workbench primero")
            raise


class ServicioProductos:
    """Servicio para operaciones con productos"""
    
    def __init__(self, almacen_db):
        self.almacen_db = almacen_db
        self.tabla = almacen_db.tabla_productos
    
    def obtener_producto(self, id_producto):
        """Obtener un producto por ID"""
        try:
            respuesta = self.tabla.get_item(Key={'product_id': id_producto})
            return respuesta.get('Item')
        except ClientError as e:
            print(f"Error obteniendo producto: {e}")
            return None
    
    def actualizar_inventario(self, id_producto, cantidad_vendida):
        """Actualizar stock del producto después de una venta"""
        try:
            # Usar update_item con expresión de actualización atómica
            respuesta = self.tabla.update_item(
                Key={'product_id': id_producto},
                UpdateExpression='SET stock = stock - :cant',
                ConditionExpression='stock >= :cant',  # Verificar que hay suficiente stock
                ExpressionAttributeValues={
                    ':cant': cantidad_vendida
                },
                ReturnValues='UPDATED_NEW'
            )
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                print(f"Stock insuficiente para producto {id_producto}")
                return False
            print(f"Error actualizando stock: {e}")
            return False
    
    def verificar_disponibilidad(self, id_producto, cantidad_necesaria):
        """Verificar si hay suficiente stock disponible"""
        try:
            producto = self.obtener_producto(id_producto)
            if not producto:
                return False
            return producto.get('stock', 0) >= cantidad_necesaria
        except Exception as e:
            print(f"Error verificando stock: {e}")
            return False
    
    def buscar_por_nombre(self, nombre):
        """Buscar productos por nombre (búsqueda parcial)"""
        try:
            respuesta = self.tabla.scan(
                FilterExpression='contains(#n, :nombre)',
                ExpressionAttributeNames={'#n': 'name'},
                ExpressionAttributeValues={':nombre': nombre}
            )
            return respuesta.get('Items', [])
        except ClientError as e:
            print(f"Error buscando por nombre: {e}")
            return []
    
    def buscar_por_marca(self, marca):
        """Buscar productos por marca usando GSI brand-index"""
        try:
            respuesta = self.tabla.query(
                IndexName='brand-index',
                KeyConditionExpression='brand = :marca',
                ExpressionAttributeValues={':marca': marca}
            )
            return respuesta.get('Items', [])
        except ClientError as e:
            print(f"Error buscando por marca: {e}")
            return []
    
    def listar_por_tipo(self, tipo_producto):
        """Listar productos por tipo usando GSI type-index"""
        try:
            respuesta = self.tabla.query(
                IndexName='type-index',
                KeyConditionExpression='#t = :tipo',
                ExpressionAttributeNames={'#t': 'type'},
                ExpressionAttributeValues={':tipo': tipo_producto}
            )
            return respuesta.get('Items', [])
        except ClientError as e:
            print(f"Error listando por tipo: {e}")
            return []


class ServicioCarrito:
    """Servicio para operaciones con carritos"""
    
    def __init__(self, almacen_db):
        self.almacen_db = almacen_db
        self.tabla = almacen_db.tabla_carritos
        self.servicio_productos = ServicioProductos(almacen_db)
    
    def obtener_carrito(self, id_usuario):
        """Obtener carrito del usuario"""
        try:
            respuesta = self.tabla.get_item(Key={'user_id': id_usuario})
            carrito = respuesta.get('Item')
            
            if not carrito:
                return {'user_id': id_usuario, 'items': {}, 'total': Decimal('0')}
            
            return carrito
        except ClientError as e:
            print(f"Error obteniendo carrito: {e}")
            return {'user_id': id_usuario, 'items': {}, 'total': Decimal('0')}
    
    def agregar_al_carrito(self, id_usuario, id_producto, cantidad):
        """Agregar producto al carrito"""
        try:
            # Obtener información del producto
            producto = self.servicio_productos.obtener_producto(id_producto)
            if not producto:
                return False
            
            # Obtener carrito actual
            carrito = self.obtener_carrito(id_usuario)
            
            # Agregar o actualizar producto en el carrito
            if id_producto in carrito['items']:
                carrito['items'][id_producto]['quantity'] += cantidad
            else:
                carrito['items'][id_producto] = {
                    'name': producto['name'],
                    'price': producto['price'],
                    'quantity': cantidad
                }
            
            # Calcular total
            total = Decimal('0')
            for item in carrito['items'].values():
                total += Decimal(str(item['price'])) * item['quantity']
            
            carrito['total'] = total
            carrito['updated_at'] = datetime.now().isoformat()
            
            # Guardar carrito
            self.tabla.put_item(Item=carrito)
            return True
            
        except Exception as e:
            print(f"Error agregando al carrito: {e}")
            return False
    
    def actualizar_item_carrito(self, id_usuario, id_producto, cantidad):
        """Actualizar cantidad de un producto en el carrito"""
        try:
            carrito = self.obtener_carrito(id_usuario)
            
            if id_producto not in carrito['items']:
                return False
            
            # Actualizar cantidad
            carrito['items'][id_producto]['quantity'] = cantidad
            
            # Recalcular total
            total = Decimal('0')
            for item in carrito['items'].values():
                total += Decimal(str(item['price'])) * item['quantity']
            
            carrito['total'] = total
            carrito['updated_at'] = datetime.now().isoformat()
            
            self.tabla.put_item(Item=carrito)
            return True
            
        except Exception as e:
            print(f"Error actualizando carrito: {e}")
            return False
    
    def eliminar_del_carrito(self, id_usuario, id_producto):
        """Eliminar producto del carrito"""
        try:
            carrito = self.obtener_carrito(id_usuario)
            
            if id_producto not in carrito['items']:
                return False
            
            # Eliminar producto
            del carrito['items'][id_producto]
            
            # Recalcular total
            total = Decimal('0')
            for item in carrito['items'].values():
                total += Decimal(str(item['price'])) * item['quantity']
            
            carrito['total'] = total
            carrito['updated_at'] = datetime.now().isoformat()
            
            self.tabla.put_item(Item=carrito)
            return True
            
        except Exception as e:
            print(f"Error eliminando del carrito: {e}")
            return False
    
    def limpiar_carrito(self, id_usuario):
        """Limpiar carrito del usuario"""
        try:
            self.tabla.delete_item(Key={'user_id': id_usuario})
            return True
        except ClientError as e:
            print(f"Error limpiando carrito: {e}")
            return False


class ServicioOrdenes:
    """Servicio para operaciones con órdenes"""
    
    def __init__(self, almacen_db):
        self.almacen_db = almacen_db
        self.tabla = almacen_db.tabla_ordenes
        self.servicio_carrito = ServicioCarrito(almacen_db)
        self.servicio_productos = ServicioProductos(almacen_db)
    
    def finalizar_compra(self, id_usuario):
        """Finalizar compra y crear orden con actualización de inventario"""
        try:
            # Obtener carrito
            carrito = self.servicio_carrito.obtener_carrito(id_usuario)
            
            if not carrito.get('items'):
                return {'success': False, 'error': 'Carrito vacío'}
            
            # PASO 1: Verificar disponibilidad de stock para todos los productos
            for id_producto, item in carrito['items'].items():
                if not self.servicio_productos.verificar_disponibilidad(
                    id_producto, 
                    item['quantity']
                ):
                    producto = self.servicio_productos.obtener_producto(id_producto)
                    return {
                        'success': False, 
                        'error': f'Stock insuficiente para {item["name"]}. Disponible: {producto.get("stock", 0)}'
                    }
            
            # PASO 2: Actualizar el stock de cada producto
            productos_actualizados = []
            for id_producto, item in carrito['items'].items():
                exito = self.servicio_productos.actualizar_inventario(
                    id_producto, 
                    item['quantity']
                )
                if not exito:
                    # Si falla la actualización, revertir cambios anteriores
                    self._revertir_cambios_inventario(productos_actualizados)
                    return {
                        'success': False,
                        'error': f'Error actualizando stock para {item["name"]}'
                    }
                productos_actualizados.append({
                    'product_id': id_producto,
                    'quantity': item['quantity']
                })
            
            # PASO 3: Crear orden
            id_orden = f"order_{uuid.uuid4().hex[:12]}"
            orden = {
                'order_id': id_orden,
                'user_id': id_usuario,
                'items': carrito['items'],
                'total': carrito['total'],
                'status': 'completed',
                'created_at': datetime.now().isoformat()
            }
            
            # Guardar orden
            self.tabla.put_item(Item=orden)
            
            # PASO 4: Limpiar carrito
            self.servicio_carrito.limpiar_carrito(id_usuario)
            
            print(f"✓ Compra finalizada. Orden: {id_orden}")
            print(f"✓ Stock actualizado para {len(productos_actualizados)} productos")
            
            return {'success': True, 'order_id': id_orden}
            
        except Exception as e:
            print(f"Error finalizando compra: {e}")
            return {'success': False, 'error': str(e)}
    
    def _revertir_cambios_inventario(self, productos_actualizados):
        """Revertir actualizaciones de stock en caso de error"""
        print("⚠ Revirtiendo cambios de stock...")
        for info_producto in productos_actualizados:
            try:
                # Sumar de vuelta la cantidad
                self.servicio_productos.tabla.update_item(
                    Key={'product_id': info_producto['product_id']},
                    UpdateExpression='SET stock = stock + :cant',
                    ExpressionAttributeValues={
                        ':cant': info_producto['quantity']
                    }
                )
                print(f"✓ Stock revertido para {info_producto['product_id']}")
            except Exception as e:
                print(f"✗ Error revirtiendo stock para {info_producto['product_id']}: {e}")
    
    def obtener_ordenes_usuario(self, id_usuario):
        """Obtener todas las órdenes de un usuario"""
        try:
            respuesta = self.tabla.query(
                IndexName='user-orders-index',
                KeyConditionExpression='user_id = :id_usuario',
                ExpressionAttributeValues={':id_usuario': id_usuario}
            )
            return respuesta.get('Items', [])
        except ClientError as e:
            print(f"Error obteniendo órdenes: {e}")
            return []
    
    def obtener_resumen_ordenes(self, id_usuario):
        """Obtener resumen de órdenes del usuario"""
        try:
            ordenes = self.obtener_ordenes_usuario(id_usuario)
            
            total_gastado = Decimal('0')
            for orden in ordenes:
                total_gastado += Decimal(str(orden.get('total', 0)))
            
            return {
                'total_orders': len(ordenes),
                'total_spent': float(total_gastado),
                'orders': ordenes
            }
        except Exception as e:
            print(f"Error obteniendo resumen: {e}")
            return {
                'total_orders': 0,
                'total_spent': 0,
                'orders': []
            }


def insertar_productos():
    """Insertar productos de ejemplo en DynamoDB"""
    dynamodb = boto3.resource(
        'dynamodb',
        endpoint_url='http://localhost:8000',
        region_name='us-east-1',
        aws_access_key_id='fake',
        aws_secret_access_key='fake'
    )
    
    tabla = dynamodb.Table('Products')
    
    productos = [
        {
            'product_id': 'prod_001',
            'name': 'iPhone 15',
            'brand': 'Apple',
            'type': 'Smartphone',
            'price': Decimal('999.99'),
            'description': 'Último modelo de iPhone con tecnología A17',
            'stock': 50
        },
        {
            'product_id': 'prod_002',
            'name': 'Galaxy S24',
            'brand': 'Samsung',
            'type': 'Smartphone',
            'price': Decimal('849.99'),
            'description': 'Smartphone Android premium con cámara avanzada',
            'stock': 30
        },
        {
            'product_id': 'prod_003',
            'name': 'MacBook Pro',
            'brand': 'Apple',
            'type': 'Laptop',
            'price': Decimal('1999.99'),
            'description': 'Laptop profesional con chip M3',
            'stock': 15
        },
        {
            'product_id': 'prod_004',
            'name': 'ThinkPad X1',
            'brand': 'Lenovo',
            'type': 'Laptop',
            'price': Decimal('1299.99'),
            'description': 'Laptop empresarial ultraligera',
            'stock': 20
        },
        {
            'product_id': 'prod_005',
            'name': 'AirPods Pro',
            'brand': 'Apple',
            'type': 'Audífonos',
            'price': Decimal('249.99'),
            'description': 'Audífonos inalámbricos con cancelación de ruido',
            'stock': 100
        },
        {
            'product_id': 'prod_006',
            'name': 'WH-1000XM4',
            'brand': 'Sony',
            'type': 'Audífonos',
            'price': Decimal('349.99'),
            'description': 'Audífonos over-ear con cancelación de ruido premium',
            'stock': 25
        }
    ]
    
    print("Insertando productos en DynamoDB...")
    
    try:
        with tabla.batch_writer() as batch:
            for producto in productos:
                batch.put_item(Item=producto)
                print(f"✓ Insertado: {producto['name']}")
        
        print(f"\n¡Éxito! Se insertaron {len(productos)} productos.")
        
        print("\nVerificando productos insertados:")
        respuesta = tabla.scan()
        print(f"Total de productos en la base de datos: {respuesta['Count']}")
        
    except ClientError as e:
        print(f"Error al insertar productos: {e}")

if __name__ == "__main__":
    insertar_productos()