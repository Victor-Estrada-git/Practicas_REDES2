import boto3
from decimal import Decimal
from botocore.exceptions import ClientError

def insert_products():
    dynamodb = boto3.resource(
        'dynamodb',
        endpoint_url='http://localhost:8000',
        region_name='us-east-1',
        aws_access_key_id='fake',
        aws_secret_access_key='fake'
    )

    table = dynamodb.Table('Products')
    
    products = [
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
        with table.batch_writer() as batch:
            for product in products:
                batch.put_item(Item=product)
                print(f"✓ Insertado: {product['name']}")
        
        print(f"\n¡Éxito! Se insertaron {len(products)} productos.")
        
        print("\nVerificando productos insertados:")
        response = table.scan()
        print(f"Total de productos en la base de datos: {response['Count']}")
        
    except ClientError as e:
        print(f"Error al insertar productos: {e}")

if __name__ == "__main__":
    insert_products()