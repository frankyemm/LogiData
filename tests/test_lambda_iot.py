import pytest
import base64
import json
import os
import sys
import boto3
from moto import mock_dynamodb

# Configuramos credenciales falsas ANTES de importar nada que use boto3
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_SECURITY_TOKEN"] = "testing"
os.environ["AWS_SESSION_TOKEN"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["DYNAMO_TABLE"] = "logidata-test-events"

# Añadimos la ruta para poder importar tu lambda
sys.path.append(os.path.join(os.path.dirname(__file__), '../scripts'))

# Ahora sí, importamos tu código
import lambda_iot

@mock_dynamodb
def test_lambda_filtra_ok_y_guarda_critico():
    """
    Este test levanta un DynamoDB falso en memoria, le inyecta 2 eventos
    (uno OK y uno TEMP_CRITICA) y verifica que solo el crítico se guarde.
    """
    # 1. SETUP: Crear la tabla falsa en memoria
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    table = dynamodb.create_table(
        TableName=os.environ["DYNAMO_TABLE"],
        KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
        BillingMode='PAY_PER_REQUEST'
    )

    # 2. MOCK DATA: Creamos un payload de Kinesis
    evento_ok = {"vehiculo": "V1", "timestamp": "2026-01-01 10:00:00", "temperatura": 10.0, "latitud": 0.0, "longitud": 0.0, "evento": "OK"}
    evento_critico = {"vehiculo": "V2", "timestamp": "2026-01-01 10:05:00", "temperatura": 25.0, "latitud": 0.0, "longitud": 0.0, "evento": "TEMP_CRITICA"}
    
    # Codificamos a Base64 simulando cómo lo envía AWS
    b64_ok = base64.b64encode(json.dumps(evento_ok).encode('utf-8')).decode('utf-8')
    b64_critico = base64.b64encode(json.dumps(evento_critico).encode('utf-8')).decode('utf-8')

    # Simulamos la estructura del JSON que Kinesis le pasa a la Lambda
    event = {
        "Records":[
            {"kinesis": {"data": b64_ok}},
            {"kinesis": {"data": b64_critico}}
        ]
    }

    # 3. EJECUCIÓN: Llamamos a tu función
    response = lambda_iot.lambda_handler(event, None)

    # 4. ASERCIONES (Tests)
    assert response['statusCode'] == 200
    assert "Procesados 2 registros" in response['body']

    # Verificamos la base de datos falsa. Debería haber solo 1 registro (el crítico)
    db_items = table.scan()['Items']
    assert len(db_items) == 1
    assert db_items[0]['vehiculo'] == "V2"
    assert db_items[0]['temperatura'] == "25.0"