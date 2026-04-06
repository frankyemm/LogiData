import json
import base64
import os
import boto3
import uuid
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('DYNAMO_TABLE', 'logidata-franky-events')
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    records_processed = 0
    
    for record in event['Records']:
        # Kinesis envía los datos codificados en Base64
        payload = base64.b64decode(record['kinesis']['data']).decode('utf-8')
        data = json.loads(payload)
        
        # LÓGICA DE NEGOCIO: Filtrar solo eventos críticos
        if data.get('evento') == 'TEMP_CRITICA':
            print(f"⚠️ ALERTA DETECTADA: Vehículo {data['vehiculo']} a {data['temperatura']}°C")
            
            # Guardar en DynamoDB
            table.put_item(
                Item={
                    'id': str(uuid.uuid4()), # Hash Key
                    'vehiculo': data['vehiculo'],
                    'timestamp': data['timestamp'],
                    'temperatura': Decimal(str(data['temperatura'])),
                    'latitud': Decimal(str(data['latitud'])),
                    'longitud': Decimal(str(data['longitud']))
                }
            )
        records_processed += 1
        
    return {'statusCode': 200, 'body': f"Procesados {records_processed} registros"}
