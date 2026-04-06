from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.amazon.aws.operators.glue import GlueJobOperator
from airflow.providers.amazon.aws.operators.glue_crawler import GlueCrawlerOperator
from airflow.operators.bash import BashOperator

# Parámetros por defecto para robustez
default_args = {
    'owner': 'franky',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=2),
}

with DAG(
    'logidata_etl_pipeline',
    default_args=default_args,
    description='Pipeline Batch Completo: Ingesta -> Crawler -> Silver -> Gold',
    schedule='@daily',
    start_date=datetime(2023, 1, 1),
    catchup=False,
    tags=['logidata', 'etl'],
) as dag:

    # 1. Tarea de Ingesta (Local a S3 Bronze)
    ingest_to_bronze = BashOperator(
        task_id='ingest_local_to_s3_bronze',
        bash_command='cd /home/franky/Escritorio/logidata-project && export BRONZE_BUCKET=logidata-franky-bronze && python3 scripts/ingest_to_bronze.py',
    )

    # 2. Crawler (NUEVO: Cataloga los datos en el Glue Data Catalog)
    # Sin esto, los Jobs de Glue no sabrán que hay datos nuevos en las tablas
    run_crawler = GlueCrawlerOperator(
        task_id='run_bronze_crawler',
        config={'Name': 'logidata-franky-bronze-crawler'},
        aws_conn_id='aws_default',
        region_name='us-east-1',
        wait_for_completion=True, # Airflow se queda esperando a que el Crawler termine
    )

    # 3. Transformación: Bronze a Silver (Limpieza y tipos de datos)
    bronze_to_silver = GlueJobOperator(
        task_id='glue_bronze_to_silver',
        job_name='logidata-franky-bronze-to-silver',
        aws_conn_id='aws_default',
        region_name='us-east-1',
        wait_for_completion=True,
    )

    # 4. Transformación: Silver a Gold (Modelo Dimensional Kimball)
    silver_to_gold = GlueJobOperator(
        task_id='glue_silver_to_gold',
        job_name='logidata-franky-silver-to-gold',
        aws_conn_id='aws_default',
        region_name='us-east-1',
        wait_for_completion=True,
    )

    # EL FLUJO COMPLETO ORQUESTADO
    ingest_to_bronze >> run_crawler >> bronze_to_silver >> silver_to_gold
