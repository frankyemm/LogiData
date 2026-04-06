import sys
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql.functions import col, to_timestamp

# Inicialización
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)

job.init("bronze_to_silver", {})

SILVER_BUCKET = "s3://logidata-franky-silver"
BRONZE_BUCKET = "s3://logidata-franky-bronze"

def read_from_bronze(table_name):
    """
    Lectura directa desde S3 (evita errores del Glue Catalog)
    """
    if table_name == "iot":
        path = f"{BRONZE_BUCKET}/iot/sensores/"
    else:
        path = f"{BRONZE_BUCKET}/transaccional/{table_name}/"

    print(f"Leyendo desde: {path}")

    df = spark.read \
        .option("header", True) \
        .option("inferSchema", True) \
        .csv(path)

    return df

def validate_data_quality(df, table_name):
    print(f"🧪 Ejecutando Data Quality Tests para {table_name}...")
    
    # Test 1: Verificar que no hay filas vacías completas
    if df.count() == 0:
        raise ValueError(f"🚨 DQ ERROR: La tabla {table_name} está vacía. Abortando.")

    # Test 2: Integridad de Llaves Primarias (No Nulos)
    pk_mapping = {
        "pedidos": "id_pedido",
        "clientes": "id_cliente",
        "catalogo": "id_producto",
        "entregas": "id_pedido"
    }
    
    if table_name in pk_mapping:
        pk_col = pk_mapping[table_name]
        nulos = df.filter(col(pk_col).isNull()).count()
        if nulos > 0:
            raise ValueError(f"🚨 DQ ERROR: Integridad referencial rota en {table_name}. Hay {nulos} registros con {pk_col} NULO.")
            
    # Test 3: Reglas de Negocio Específicas
    if table_name == "pedidos":
        # Ningún pedido debería tener un monto negativo
        montos_negativos = df.filter(col("monto") < 0).count()
        if montos_negativos > 0:
            raise ValueError(f"🚨 DQ ERROR: Lógica de negocio rota. Se encontraron {montos_negativos} pedidos con monto negativo.")

    print(f"✅ Data Quality Tests pasados para {table_name}.")

def process_table(table_name, target_folder):
    print(f"Procesando tabla: {table_name}...")

    # ✅ 1. Leer desde S3 directamente
    df = read_from_bronze(table_name)

    # ✅ 2. Limpieza básica
    df_clean = df.dropDuplicates()

    # ✅ 3. Transformaciones de fechas
    columnas_fecha = ["fecha", "hora_programada", "hora_real", "timestamp"]

    for c in columnas_fecha:
        if c in df_clean.columns:
            df_clean = df_clean.withColumn(c, to_timestamp(col(c)))

    # ✅ 4. Validación de Calidad de Datos
    validate_data_quality(df_clean, table_name)

    # ✅ 5. Escritura en Parquet (Silver)
    target_path = f"{SILVER_BUCKET}/{target_folder}/"

    df_clean.write \
        .mode("overwrite") \
        .parquet(target_path)

    print(f"✅ {table_name} guardada en {target_path}")


def main():
    tablas = ["clientes", "catalogo", "pedidos", "entregas"]

    for t in tablas:
        process_table(t, f"transaccional/{t}")

    # IoT
    process_table("iot", "iot/sensores")

    job.commit()


if __name__ == "__main__":
    main()