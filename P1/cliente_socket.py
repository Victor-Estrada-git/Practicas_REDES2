import socket
import json
import uuid
from datetime import datetime

class ClienteTienda:
    def __init__(self, host='localhost', puerto=12345):
        self.host = host
        self.puerto = puerto
        self.socket = None
        self.id_usuario = str(uuid.uuid4())[:8]
        self.conectado = False
        
    def conectar_servidor(self):
        """Conectar al servidor"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.puerto))
            self.conectado = True
            print(f"Conectado al servidor {self.host}:{self.puerto}")
            print(f"ID de usuario: {self.id_usuario}")
            
            datos_bienvenida = self.socket.recv(4096)
            if datos_bienvenida:
                msg_bienvenida = json.loads(datos_bienvenida.decode('utf-8'))
                print(f"\n{msg_bienvenida['message']}")
                
            return True
            
        except ConnectionRefusedError:
            print(f"No se pudo conectar al servidor {self.host}:{self.puerto}")
            print("Asegúrate de que el servidor esté ejecutándose")
            return False
        except Exception as e:
            print(f"Error conectando al servidor: {e}")
            return False
    
    def enviar_peticion(self, peticion):
        """Enviar solicitud al servidor"""
        try:
            peticion['user_id'] = self.id_usuario
            mensaje = json.dumps(peticion, ensure_ascii=False)
            self.socket.send(mensaje.encode('utf-8'))
            
            # Recibir respuesta
            datos_respuesta = self.socket.recv(4096)
            if datos_respuesta:
                return json.loads(datos_respuesta.decode('utf-8'))
            return None
            
        except Exception as e:
            print(f"Error en comunicación con el servidor: {e}")
            return None
    
    def mostrar_productos(self, productos):
        """Mostrar lista de productos formateada"""
        if not productos:
            print("No se encontraron productos.")
            return
            
        print("\n" + "="*90)
        print(f"{'ID':<12} {'Nombre':<20} {'Marca':<15} {'Tipo':<15} {'Precio':<10} {'Stock':<8}")
        print("="*90)
        
        for prod in productos:
            print(f"{prod['product_id']:<12} "
                  f"{prod['name']:<20} "
                  f"{prod['brand']:<15} "
                  f"{prod['type']:<15} "
                  f"${float(prod['price']):<9.2f} "
                  f"{prod['stock']:<8}")
        print("="*90)
    
    def mostrar_carrito(self, carrito):
        """Mostrar contenido del carrito formateado"""
        print("\n" + "="*70)
        print("                    CARRITO DE COMPRAS")
        print("="*70)
        print(f"{'ID Producto':<15} {'Producto':<20} {'Precio':<10} {'Cant.':<6} {'Subtotal':<10}")
        print("-"*70)
        
        for id_prod, item in carrito['items'].items():
            subtotal = float(item['price']) * item['quantity']
            print(f"{id_prod:<15} "
                  f"{item['name']:<20} "
                  f"${float(item['price']):<9.2f} "
                  f"{item['quantity']:<6} "
                  f"${subtotal:<9.2f}")
        
        print("-"*70)
        print(f"{'TOTAL:':<52} ${float(carrito['total']):<9.2f}")
        print("="*70)
    
    def mostrar_menu(self):
        """Mostrar menú principal"""
        print("\n" + "="*60)
        print("           TIENDA EN LÍNEA - MENÚ PRINCIPAL")
        print("="*60)
        print("1. Buscar artículos por nombre")
        print("2. Buscar artículos por marca")
        print("3. Listar artículos por tipo")
        print("4. Agregar artículo al carrito")
        print("5. Ver contenido del carrito")
        print("6. Editar carrito")
        print("7. Finalizar compra y obtener ticket")
        print("8. Ver historial de órdenes")
        print("9. Salir")
        print("="*60)
    
    def ejecutar_cliente(self):
        """Ejecutar el cliente principal"""
        if not self.conectar_servidor():
            return
        
        try:
            while self.conectado:
                self.mostrar_menu()
                
                try:
                    opcion = input("\nSelecciona una opción (1-9): ").strip()
                    
                    if opcion == '1':
                        self.buscar_por_nombre()
                    elif opcion == '2':
                        self.buscar_por_marca()
                    elif opcion == '3':
                        self.listar_por_tipo()
                    elif opcion == '4':
                        self.agregar_carrito()
                    elif opcion == '5':
                        self.ver_carrito()
                    elif opcion == '6':
                        self.editar_carrito()
                    elif opcion == '7':
                        self.finalizar_compra()
                    elif opcion == '8':
                        self.ver_ordenes()
                    elif opcion == '9':
                        self.desconectar()
                    else:
                        print("Opción inválida. Por favor selecciona 1-9.")
                        
                except KeyboardInterrupt:
                    print("\nDesconectando...")
                    self.desconectar()
                    
        except Exception as e:
            print(f"Error en el cliente: {e}")
        finally:
            self.desconectar()
    
    def buscar_por_nombre(self):
        """Buscar productos por nombre"""
        print("\n--- BUSCAR POR NOMBRE ---")
        nombre = input("Ingresa el nombre (o parte del nombre) del producto: ").strip()
        
        if not nombre:
            print("Nombre no puede estar vacío.")
            return
        
        peticion = {'action': 'search_by_name', 'name': nombre}
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'search_results':
                print(f"\n{respuesta['message']}")
                print(f"Se encontraron {respuesta['count']} productos:")
                self.mostrar_productos(respuesta['products'])
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def buscar_por_marca(self):
        """Buscar productos por marca"""
        print("\n--- BUSCAR POR MARCA ---")
        print("Marcas disponibles: Apple, Samsung, Lenovo, Sony")
        marca = input("Ingresa la marca: ").strip()
        
        if not marca:
            print("Marca no puede estar vacía.")
            return
        
        peticion = {'action': 'search_by_brand', 'brand': marca}
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'search_results':
                print(f"\n{respuesta['message']}")
                print(f"Se encontraron {respuesta['count']} productos:")
                self.mostrar_productos(respuesta['products'])
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def listar_por_tipo(self):
        """Listar productos por tipo"""
        print("\n--- LISTAR POR TIPO ---")
        print("Tipos disponibles: Smartphone, Laptop, Audífonos")
        tipo = input("Ingresa el tipo de producto: ").strip()
        
        if not tipo:
            print("Tipo no puede estar vacío.")
            return
        
        peticion = {'action': 'list_by_type', 'type': tipo}
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'search_results':
                print(f"\n{respuesta['message']}")
                print(f"Se encontraron {respuesta['count']} productos:")
                self.mostrar_productos(respuesta['products'])
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def agregar_carrito(self):
        """Agregar producto al carrito"""
        print("\n--- AGREGAR AL CARRITO ---")
        id_producto = input("Ingresa el ID del producto: ").strip()
        
        if not id_producto:
            print("ID del producto no puede estar vacío.")
            return
        
        try:
            cantidad = int(input("Ingresa la cantidad: ").strip())
            if cantidad <= 0:
                print("La cantidad debe ser mayor a 0.")
                return
        except ValueError:
            print("Cantidad inválida. Debe ser un número.")
            return
        
        peticion = {
            'action': 'add_to_cart',
            'product_id': id_producto,
            'quantity': cantidad
        }
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'success':
                print(f"\n✓ {respuesta['message']}")
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def ver_carrito(self):
        """Ver contenido del carrito"""
        print("\n--- CONTENIDO DEL CARRITO ---")
        
        peticion = {'action': 'view_cart'}
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'cart_content':
                self.mostrar_carrito(respuesta['cart'])
            elif respuesta['type'] == 'cart_empty':
                print(f"\n{respuesta['message']}")
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def editar_carrito(self):
        """Editar carrito de compras"""
        print("\n--- EDITAR CARRITO ---")
        
        # Primero mostrar el carrito actual
        peticion_carrito = {'action': 'view_cart'}
        respuesta_carrito = self.enviar_peticion(peticion_carrito)
        
        if not respuesta_carrito:
            print("Error obteniendo el carrito.")
            return
        
        if respuesta_carrito['type'] == 'cart_empty':
            print("Tu carrito está vacío. No hay nada que editar.")
            return
        
        if respuesta_carrito['type'] == 'cart_content':
            self.mostrar_carrito(respuesta_carrito['cart'])
            
            print("\nOpciones de edición:")
            print("1. Cambiar cantidad de un producto")
            print("2. Eliminar un producto")
            print("3. Volver al menú principal")
            
            opcion = input("\nSelecciona una opción (1-3): ").strip()
            
            if opcion == '1':
                self.actualizar_cantidad_carrito()
            elif opcion == '2':
                self.quitar_item_carrito()
            elif opcion == '3':
                return
            else:
                print("Opción inválida.")
    
    def actualizar_cantidad_carrito(self):
        """Actualizar cantidad de un producto en el carrito"""
        print("\n--- CAMBIAR CANTIDAD ---")
        id_producto = input("Ingresa el ID del producto a modificar: ").strip()
        
        if not id_producto:
            print("ID del producto no puede estar vacío.")
            return
        
        try:
            cantidad = int(input("Ingresa la nueva cantidad (0 para eliminar): ").strip())
            if cantidad < 0:
                print("La cantidad no puede ser negativa.")
                return
        except ValueError:
            print("Cantidad inválida. Debe ser un número.")
            return
        
        peticion = {
            'action': 'update_cart_item',
            'product_id': id_producto,
            'quantity': cantidad
        }
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'success':
                print(f"\n✓ {respuesta['message']}")
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")
    
    def quitar_item_carrito(self):
        """Eliminar un producto del carrito"""
        print("\n--- ELIMINAR PRODUCTO ---")
        id_producto = input("Ingresa el ID del producto a eliminar: ").strip()
        
        if not id_producto:
            print("ID del producto no puede estar vacío.")
            return
        
        confirmar = input(f"¿Estás seguro de eliminar {id_producto}? (s/n): ").strip().lower()
        
        if confirmar == 's' or confirmar == 'si':
            peticion = {
                'action': 'remove_from_cart',
                'product_id': id_producto
            }
            respuesta = self.enviar_peticion(peticion)
            
            if respuesta:
                if respuesta['type'] == 'success':
                    print(f"\n✓ {respuesta['message']}")
                else:
                    print(f"Error: {respuesta.get('message', 'Error desconocido')}")
        else:
            print("Operación cancelada.")
    
    def finalizar_compra(self):
        """Finalizar compra y obtener ticket"""
        print("\n--- FINALIZAR COMPRA ---")
        
        # Primero mostrar el carrito
        peticion_carrito = {'action': 'view_cart'}
        respuesta_carrito = self.enviar_peticion(peticion_carrito)
        
        if respuesta_carrito and respuesta_carrito['type'] == 'cart_content':
            print("Resumen de tu compra:")
            self.mostrar_carrito(respuesta_carrito['cart'])
            
            confirmar = input("\n¿Confirmas la compra? (s/n): ").strip().lower()
            
            if confirmar == 's' or confirmar == 'si':
                peticion = {'action': 'finalize_purchase'}
                respuesta = self.enviar_peticion(peticion)
                
                if respuesta:
                    if respuesta['type'] == 'purchase_completed':
                        self.imprimir_ticket(respuesta['order_id'], respuesta_carrito['cart'])
                    else:
                        print(f"Error: {respuesta.get('message', 'Error desconocido')}")
            else:
                print("Compra cancelada.")
        elif respuesta_carrito and respuesta_carrito['type'] == 'cart_empty':
            print("No puedes finalizar una compra con el carrito vacío.")
        else:
            print("Error obteniendo el carrito.")
    
    def imprimir_ticket(self, id_orden, carrito):
        """Imprimir ticket de compra"""
        print("\n" + "="*70)
        print("                    TICKET DE COMPRA")
        print("                   TIENDA EN LÍNEA")
        print("="*70)
        print(f"Orden ID: {id_orden}")
        print(f"Cliente: {self.id_usuario}")
        print(f"Fecha: {self.obtener_hora_actual()}")
        print("-"*70)
        print(f"{'Producto':<25} {'Precio':<10} {'Cant.':<6} {'Subtotal':<10}")
        print("-"*70)
        
        for id_prod, item in carrito['items'].items():
            subtotal = float(item['price']) * item['quantity']
            print(f"{item['name']:<25} "
                  f"${float(item['price']):<9.2f} "
                  f"{item['quantity']:<6} "
                  f"${subtotal:<9.2f}")
        
        print("-"*70)
        print(f"{'TOTAL A PAGAR:':<42} ${float(carrito['total']):<9.2f}")
        print("="*70)
        print("           ¡GRACIAS POR TU COMPRA!")
        print("="*70)
    
    def ver_ordenes(self):
        """Ver historial de órdenes"""
        print("\n--- HISTORIAL DE ÓRDENES ---")
        
        peticion = {'action': 'view_orders'}
        respuesta = self.enviar_peticion(peticion)
        
        if respuesta:
            if respuesta['type'] == 'order_history':
                self.mostrar_historial_ordenes(respuesta)
            elif respuesta['type'] == 'no_orders':
                print(f"\n{respuesta['message']}")
            else:
                print(f"Error: {respuesta.get('message', 'Error desconocido')}")

    def mostrar_historial_ordenes(self, respuesta):
        """Mostrar historial de órdenes formateado"""
        resumen = respuesta['summary']
        ordenes = respuesta['orders']
        
        print("\n" + "="*90)
        print("                    HISTORIAL DE COMPRAS")
        print("="*90)
        print(f"Total de órdenes: {resumen['total_orders']}")
        print(f"Total gastado: ${resumen['total_spent']:.2f}")
        print("="*90)
        
        for i, orden in enumerate(ordenes, 1):
            print(f"\n📦 ORDEN #{i}")
            print(f"ID: {orden['order_id']}")
            print(f"Fecha: {self.formatear_fecha(orden.get('created_at', 'N/A'))}")
            print(f"Estado: {orden.get('status', 'N/A').upper()}")
            print(f"Total: ${float(orden.get('total', 0)):.2f}")
            
            print("\nProductos:")
            print(f"{'  Nombre':<25} {'Precio':<10} {'Cant.':<6} {'Subtotal':<10}")
            print("  " + "-"*55)
            
            items = orden.get('items', {})
            for id_prod, item in items.items():
                subtotal = float(item.get('price', 0)) * item.get('quantity', 0)
                print(f"  {item.get('name', 'N/A'):<25} "
                      f"${float(item.get('price', 0)):<9.2f} "
                      f"{item.get('quantity', 0):<6} "
                      f"${subtotal:<9.2f}")
            
            print("  " + "-"*55)
        
        print("\n" + "="*90)

    def formatear_fecha(self, fecha_iso):
        """Formatear fecha ISO a formato legible"""
        try:
            dt = datetime.fromisoformat(fecha_iso.replace('Z', '+00:00'))
            return dt.strftime("%d/%m/%Y %H:%M:%S")
        except:
            return fecha_iso
    
    def obtener_hora_actual(self):
        """Obtener fecha y hora actual formateada"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def desconectar(self):
        """Desconectar del servidor"""
        self.conectado = False
        if self.socket:
            try:
                self.socket.close()
                print("Desconectado del servidor.")
            except:
                pass

if __name__ == "__main__":
    print("="*70)
    print("           CLIENTE TIENDA EN LÍNEA")
    print("="*70)
    print("Asegúrate de que el servidor esté ejecutándose antes de continuar.")
    print("Presiona Enter para conectar o Ctrl+C para salir...")
    
    try:
        input()
        cliente = ClienteTienda()
        cliente.ejecutar_cliente()
    except KeyboardInterrupt:
        print("\nSaliendo...")