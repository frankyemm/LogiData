import sys
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql.functions import (
    col, year, month, dayofmonth, hour, dayofweek,
    unix_timestamp, when
)

# Inicialización
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)

job.init("silver_to_gold", {})

SILVER_BUCKET = "s3://logidata-franky-silver"
GOLD_BUCKET = "s3://logidata-franky-gold"


def main():
    print("🚀 Iniciando transformación Silver -> Gold (Star Schema)")

    # -------------------------------------------------------------
    # 1. Leer datos desde Silver
    # -------------------------------------------------------------
    df_pedidos = spark.read.parquet(f"{SILVER_BUCKET}/transaccional/pedidos/")
    df_entregas = spark.read.parquet(f"{SILVER_BUCKET}/transaccional/entregas/")
    df_clientes = spark.read.parquet(f"{SILVER_BUCKET}/transaccional/clientes/")
    df_catalogo = spark.read.parquet(f"{SILVER_BUCKET}/transaccional/catalogo/")

    # -------------------------------------------------------------
    # DIMENSIONES
    # -------------------------------------------------------------
    print("📦 Construyendo dimensiones...")

    # Dim Cliente (limpieza básica)
    dim_cliente = df_clientes.dropDuplicates().dropna(subset=["id_cliente"])
    dim_cliente.write.mode("overwrite").parquet(f"{GOLD_BUCKET}/dim_cliente/")

    # Dim Producto
    dim_producto = df_catalogo.dropDuplicates().dropna(subset=["id_producto"])
    dim_producto.write.mode("overwrite").parquet(f"{GOLD_BUCKET}/dim_producto/")

    # -------------------------------------------------------------
    # Dim Tiempo (clave del modelo Kimball)
    # -------------------------------------------------------------
    dim_tiempo = df_pedidos.select("fecha").dropna().distinct() \
        .withColumn("anio", year(col("fecha"))) \
        .withColumn("mes", month(col("fecha"))) \
        .withColumn("dia", dayofmonth(col("fecha"))) \
        .withColumn("hora", hour(col("fecha"))) \
        .withColumn("dia_semana", dayofweek(col("fecha")))

    dim_tiempo.write.mode("overwrite").parquet(f"{GOLD_BUCKET}/dim_tiempo/")

    # -------------------------------------------------------------
    # HECHOS (FACT TABLE)
    # -------------------------------------------------------------
    print("📊 Construyendo tabla de hechos...")

    # JOIN pedidos + entregas
    df_fact = df_pedidos.alias("p").join(
        df_entregas.alias("e"),
        col("p.id_pedido") == col("e.id_pedido"),
        "left"
    )

    # Métrica clave: tiempo de entrega en minutos
    df_fact = df_fact.withColumn(
        "tiempo_entrega_minutos",
        when(col("e.hora_real").isNotNull(),
             (unix_timestamp(col("e.hora_real")) - unix_timestamp(col("p.fecha"))) / 60
        )
    )

    # Selección final (evitar basura innecesaria)
    df_fact = df_fact.select(
        col("p.id_pedido"),
        col("p.id_cliente"),
        col("p.id_producto"),
        col("p.fecha"),
        col("p.monto"),
        col("p.estado"),
        col("e.zona"),
        col("e.conductor"),
        col("e.vehiculo"),
        col("tiempo_entrega_minutos")
    )

    df_fact.write.mode("overwrite").parquet(f"{GOLD_BUCKET}/fact_pedidos/")

    print("🎯 Transformación a Gold completada.")

    job.commit()


if __name__ == "__main__":
    main()