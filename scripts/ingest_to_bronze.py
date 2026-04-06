import os
import boto3
from botocore.exceptions import NoCredentialsError, ClientError

# ==========================================================
# CONFIGURACIÓN
# ==========================================================

# Bucket desde variable de entorno
BRONZE_BUCKET = os.getenv("BRONZE_BUCKET")

# Ruta local de los CSV
BASE_PATH = os.path.join(os.getcwd(), "src")

# Mapeo de archivos → rutas en S3
FILES_MAPPING = {
    "clientes.csv": "transaccional/clientes/clientes.csv",
    "catalogo.csv": "transaccional/catalogo/catalogo.csv",
    "pedidos.csv": "transaccional/pedidos/pedidos.csv",
    "entregas.csv": "transaccional/entregas/entregas.csv",
    "sensores.csv": "iot/sensores/sensores.csv"
}

# Cliente S3
s3_client = boto3.client("s3")


# ==========================================================
# FUNCIONES
# ==========================================================

def upload_file(file_name: str, s3_key: str):
    """
    Sube un archivo a S3 con manejo de errores.
    """
    local_path = os.path.join(BASE_PATH, file_name)

    try:
        if not os.path.exists(local_path):
            raise FileNotFoundError(f"Archivo no encontrado: {local_path}")

        s3_client.upload_file(local_path, BRONZE_BUCKET, s3_key)
        print(f"✅ Subido: {file_name} → s3://{BRONZE_BUCKET}/{s3_key}")

    except FileNotFoundError as e:
        print(f"❌ Error archivo: {e}")

    except NoCredentialsError:
        print("❌ Credenciales AWS no encontradas")

    except ClientError as e:
        print(f"❌ Error AWS: {e}")

    except Exception as e:
        print(f"❌ Error inesperado: {e}")


def main():
    """
    Ejecuta la ingesta completa hacia Bronze.
    """
    if not BRONZE_BUCKET:
        raise ValueError("❌ Debes definir la variable de entorno BRONZE_BUCKET")

    print("🚀 Iniciando ingesta a Bronze...\n")

    for file_name, s3_key in FILES_MAPPING.items():
        upload_file(file_name, s3_key)

    print("\n🎯 Ingesta completada.")


# ==========================================================
# ENTRYPOINT
# ==========================================================

if __name__ == "__main__":
    main()