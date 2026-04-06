import boto3
import csv
import json
import time
import os

STREAM_NAME = "logidata-franky-iot-stream"
kinesis = boto3.client('kinesis', region_name='us-east-1')

def simulate():
    print(f"🚀 Iniciando simulador IoT hacia {STREAM_NAME}...")
    
    csv_path = os.path.join(os.getcwd(), "src", "sensores.csv")
    
    with open(csv_path, mode='r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            # Enviar el registro como JSON
            payload = json.dumps(row)
            
            response = kinesis.put_record(
                StreamName=STREAM_NAME,
                Data=payload,
                PartitionKey=row['vehiculo'] # Particionar por camión asegura el orden
            )
            
            print(f"📡 Enviado: {row['vehiculo']} - {row['evento']} - Seq: {response['SequenceNumber']}")
            time.sleep(1) # Simula 1 segundo entre lecturas

if __name__ == "__main__":
    simulate()
