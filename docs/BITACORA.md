# 📖 Bitácora de Ingeniería: Plataforma de Datos LogiData S.A.S.

## 🏗️ ÉPICA 1: Infraestructura como Código (Módulos 1 y 8)
**Objetivo:** Desplegar una infraestructura en AWS reproducible, segura y sin intervención manual ("ClickOps").

### US-01: Configuración Base y Redes Seguras
*   **Como** Ingeniero de Datos,
*   **Quiero** crear una red virtual (VPC) privada con salida a internet controlada,
*   **Para** que mis bases de datos no estén expuestas al público general.
*   **Criterios de Aceptación (Archivos involucrados):**
    *   Creación de `infra/providers.tf` y `infra/backend.tf` (Estado en S3).
    *   Creación de `infra/network.tf`: Configuración de 1 VPC, 2 Subnets públicas, 1 Internet Gateway y tablas de enrutamiento.
    *   Creación de `infra/security.tf`: Security Group que restringe los puertos 5432 (Postgres) y 5439 (Redshift) estrictamente a la IP del desarrollador, eliminando el agujero de seguridad `0.0.0.0/0`.
    *   Ocultación de secretos en `infra/terraform.tfvars` y añadido a `.gitignore`.

### US-02: Almacenamiento Data Lake (Arquitectura Medallion)
*   **Como** Arquitecto de Datos,
*   **Quiero** aprovisionar buckets S3 separados lógicamente en Bronze, Silver y Gold,
*   **Para** soportar el ciclo de vida de los datos (crudos, limpios, agregados).
*   **Criterios de Aceptación:**
    *   Creación de `infra/storage.tf` con 3 buckets.
    *   Implementación de `aws_s3_bucket_public_access_block` para asegurar el cierre hermético contra accesos no autorizados.

### US-03: Bases de Datos (Relacional, NoSQL y Data Warehouse)
*   **Como** Ingeniero de Datos,
*   **Quiero** levantar motores de bases de datos transaccionales, de eventos rápidos y analíticos,
*   **Para** soportar los distintos flujos de LogiData (Legacy, IoT, BI).
*   **Criterios de Aceptación:**
    *   Creación de `infra/databases.tf`.
    *   Aprovisionamiento de AWS RDS (PostgreSQL) para simular el sistema transaccional de la empresa.
    *   Aprovisionamiento de Amazon DynamoDB (On-Demand mode) para eventos de IoT.
    *   Aprovisionamiento de Amazon Redshift Serverless, garantizando escalabilidad y reducción de costos frente a los nodos aprovisionados (`ra3`).
    *   Creación de `infra/iam.tf` vinculando roles precisos para Glue, Lambda y Redshift (acceso a lectura S3).

---

## 💾 ÉPICA 2: Simulación del Sistema Legacy (Módulo 2)
**Objetivo:** Recrear el sistema de origen del cliente (LogiData) para tener una fuente transaccional verídica.

### US-04: Inicialización del Sistema Legacy
*   **Como** Administrador de Base de Datos,
*   **Quiero** modelar el esquema transaccional de LogiData y poblarlo con datos históricos,
*   **Para** tener un punto de partida para la extracción de datos.
*   **Criterios de Aceptación:**
    *   Creación de `sql/01_init_postgre.sql` definiendo las tablas: `clientes`, `catalogo`, `pedidos` y `entregas` con tipos de datos correctos (VARCHAR, NUMERIC, TIMESTAMP).
    *   Eliminación de Foreign Keys restrictivas temporalmente para permitir la inserción de datos fuente "sucios" (realidad de negocio).
    *   Uso de comandos `\copy` en terminal nativa para insertar miles de registros masivamente desde la carpeta `src/`.

---

## 🌊 ÉPICA 3: Data Lake - Ingesta y Catálogo (Módulo 3)
**Objetivo:** Extraer los datos y aterrizarlos en la capa Bronze.

### US-05: Ingesta Batch a S3 (Bronze)
*   **Como** Ingeniero de Datos,
*   **Quiero** extraer los datos del sistema origen de forma programática,
*   **Para** almacenarlos en su estado original en el Data Lake.
*   **Criterios de Aceptación:**
    *   Creación de `scripts/ingest_to_bronze.py` usando `boto3`.
    *   Organización jerárquica obligatoria en S3 (`transaccional/tabla/archivo.csv`) y control de excepciones (manejo de credenciales y rutas locales).

### US-06: Descubrimiento de Datos (AWS Glue Data Catalog)
*   **Como** Analista de Datos,
*   **Quiero** que un Crawler escanee los archivos CSV recién ingeridos,
*   **Para** tener una base de datos virtual que Spark pueda consultar.
*   **Criterios de Aceptación:**
    *   Creación de `infra/glue.tf`.
    *   Aprovisionamiento de `aws_glue_catalog_database` y `aws_glue_crawler`.
    *   El crawler identifica correctamente 5 tablas bajo el prefijo configurado.

---

## ⚙️ ÉPICA 4: Procesamiento Batch & Lakehouse (Módulo 4)
**Objetivo:** Limpiar y modelar los datos usando el poder distribuido de Apache Spark.

### US-07: Transformación a Silver (Limpieza y Parquet)
*   **Como** Data Engineer,
*   **Quiero** procesar la capa Bronze, castear fechas y comprimir los datos a formato Parquet,
*   **Para** optimizar el almacenamiento y la lectura para fases posteriores.
*   **Criterios de Aceptación:**
    *   Creación de `scripts/bronze_to_silver.py` usando PySpark.
    *   Iteración dinámica para aplicar `to_timestamp` en columnas de fecha clave.
    *   Creación de recursos `aws_glue_job` en Terraform para ejecutar el script Serverless.

### US-08: Transformación a Gold (Modelo Kimball en S3)
*   **Como** Arquitecto de Datos,
*   **Quiero** construir un Modelo Dimensional (Star Schema) basado en la capa Silver,
*   **Para** preparar los datos para análisis eficiente de Business Intelligence.
*   **Criterios de Aceptación:**
    *   Creación de `scripts/silver_to_gold.py` (PySpark).
    *   Generación de dimensiones: `dim_cliente`, `dim_producto` y `dim_tiempo` (extracción de día, mes, año, hora usando pyspark functions).
    *   Generación de `fact_pedidos` mediante un `LEFT JOIN` entre pedidos y entregas.
    *   Cálculo de métrica de negocio con lógica compleja: `tiempo_entrega_minutos` usando `unix_timestamp`.

---

## ⚡ ÉPICA 5: Streaming en Tiempo Real / Arquitectura Kappa (Módulo 5)
**Objetivo:** Procesamiento de eventos de IoT al vuelo.

### US-09: Pipeline de Eventos IoT
*   **Como** Analista de Logística,
*   **Quiero** recibir y evaluar las señales de los sensores de la flota en tiempo real,
*   **Para** guardar inmediatamente alertas críticas de temperatura en una base NoSQL.
*   **Criterios de Aceptación:**
    *   Creación de `infra/streaming.tf` provisionando `aws_kinesis_stream` y `aws_lambda_function`.
    *   Asignación de políticas de ejecución de Lambda para leer Kinesis y escribir en DynamoDB.
    *   Creación de `scripts/lambda_iot.py` con decodificación Base64 y lógica de filtrado de eventos `TEMP_CRITICA` usando tipo `Decimal` para compatibilidad con `boto3`.
    *   Creación de `scripts/simulator.py` para emitir cargas JSON asíncronas simulando los camiones.

---

## 🤖 ÉPICA 6: Orquestación (Módulo 6)
**Objetivo:** Eliminar la ejecución manual, creando un pipeline autónomo.

### US-10: Pipeline Automatizado con Apache Airflow
*   **Como** Ingeniero de Datos,
*   **Quiero** orquestar todo el flujo Batch mediante Grafos Acíclicos Dirigidos (DAGs),
*   **Para** asegurar dependencias correctas (Ingesta -> Crawler -> Silver -> Gold).
*   **Criterios de Aceptación:**
    *   Levantamiento de entorno local de Airflow.
    *   Creación de `airflow/dags/logidata_pipeline.py`.
    *   Uso de `BashOperator` para scripts locales, `GlueCrawlerOperator` para catalogar y `GlueJobOperator` para Spark.
    *   Definición estricta de flujo: `ingest >> crawler >> bronze_to_silver >> silver_to_gold`.

---

## 📊 ÉPICA 7: Data Warehouse y Automatización Total (Módulo 7)
**Objetivo:** Ingesta final para BI y automatización "One-Click" del ciclo de vida de la infraestructura.

### US-11: Carga MPP a Redshift
*   **Como** Gerente de Negocios,
*   **Quiero** tener los datos agregados en un motor de Data Warehouse masivamente paralelo,
*   **Para** conectarle herramientas analíticas (QuickSight) sin degradar el rendimiento.
*   **Criterios de Aceptación:**
    *   Creación de `sql/02_init_redshift.sql` con el DDL del modelo dimensional (ajustado con `FLOAT8` para evitar el error Parquet `15007`).
    *   Creación de plantilla `sql/03_copy_redshift.sql` utilizando el comando nativo `COPY` desde S3 IAM Role.

### US-12: The Master Script (Automatización Extrema)
*   **Como** Ingeniero DevOps/Data,
*   **Quiero** un script que orqueste la infraestructura, la base de datos local, Airflow y Redshift,
*   **Para** levantar todo el proyecto con un solo comando.
*   **Criterios de Aceptación:**
    *   Creación de `run_pipeline.sh`.
    *   Extracción dinámica de credenciales, Endpoints y Roles IAM utilizando `terraform output` y `aws cli`.
    *   *Polling asíncrono* de la terminal de Airflow (`awk`, `grep`) monitoreando el estado del DAG hasta su fase "success".
    *   Inyección dinámica de variables mediante `sed` para disparar el COPY en Redshift.
    *   Creación paralela de `destroy.sh` para vaciar los buckets recursivamente y hacer `terraform destroy` asegurando control de costos ($0 retenidos).

