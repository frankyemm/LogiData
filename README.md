# 🚛 LogiData S.A.S. - Modern Data Platform (Lakehouse + Lambda Architecture)

Este repositorio contiene la implementación End-to-End de una Plataforma de Datos Moderna para LogiData S.A.S., una empresa ficticia de logística. 

El proyecto resuelve el problema de la fragmentación de datos transaccionales (sistemas legacy) y la necesidad de procesar telemetría de vehículos en tiempo real (IoT). Se construyó utilizando infraestructura como código (IaC), orquestación automatizada y procesamiento distribuido.

**Cero "ClickOps". 100% Código.** Todo el entorno se levanta con un solo script de Bash y se destruye de la misma manera.

---

## 🏗️ Arquitectura del Sistema

El sistema implementa una **Arquitectura Lambda** acoplada a un paradigma **Lakehouse**.

### 1. Capa Batch (Lakehouse - Medallion Architecture)
Procesa la información histórica y transaccional diaria.
*   **Fuente:** PostgreSQL (AWS RDS) simulando el sistema Legacy.
*   **Data Lake (AWS S3):**
    *   🥉 **Bronze:** Datos crudos (CSV) particionados por entidad.
    *   🥈 **Silver:** Datos limpios, normalizados, tipados y comprimidos en **Parquet**.
    *   🥇 **Gold:** Modelo dimensional (Kimball / Star Schema) listo para análisis de negocio.
*   **Procesamiento:** AWS Glue Jobs (PySpark).
*   **Data Warehouse:** Amazon Redshift Serverless (Carga masiva vía `COPY` desde Gold).

### 2. Capa Streaming (Arquitectura Kappa para IoT)
Procesa señales de sensores GPS y temperatura de los camiones en tiempo real.
*   **Ingesta:** AWS Kinesis Data Streams.
*   **Procesamiento:** AWS Lambda (Decodificación Base64 y filtrado de anomalías).
*   **Almacenamiento de Alertas:** Amazon DynamoDB (Tabla NoSQL rápida y escalable).

### 3. Orquestación y Automatización
*   **IaC:** Terraform (Despliegue total de la nube).
*   **Orquestación ETL:** Apache Airflow (DAGs automatizados).
*   **Master Script:** Bash puro para enlazar Terraform, SQL, Airflow y Redshift.

---

## 🛠️ Stack Tecnológico

| Categoría | Herramientas |
| :--- | :--- |
| **Cloud Provider** | AWS |
| **Infraestructura como Código** | Terraform |
| **Orquestación** | Apache Airflow, Bash Scripting |
| **Procesamiento Distribuido** | PySpark (AWS Glue ETL) |
| **Almacenamiento Analítico** | Amazon S3, Amazon Redshift Serverless |
| **Bases de Datos Operacionales** | PostgreSQL (RDS), Amazon DynamoDB |
| **Streaming & Eventos** | Amazon Kinesis, AWS Lambda |

---

## 📁 Estructura del Proyecto

```text
logidata-project/
├── airflow/
│   └── dags/
│       └── logidata_pipeline.py   # DAG de Airflow que orquesta la ingesta y PySpark.
├── docs/
│   ├── ARCHITECTURE.md            # Documentación de la arquitectura.
│   ├── BITACORA.md                # Bitácora de cambios y decisiones.
│   ├── DATA_MODEL.md              # Modelo de datos y esquemas.
│   └── Proyecto Transversal_ Caso LogiData S.A.S. _ Ing. Datos.pdf # Documentación del proyecto
├── infra/                         # Terraform IaC
│   ├── backend.tf                 # Configuración de estado remoto en S3.
│   ├── databases.tf               # RDS, DynamoDB y Redshift Serverless.
│   ├── glue_jobs.tf               # Jobs ETL y Crawler.
│   ├── iam.tf                     # Roles y políticas estrictas (Least Privilege).
│   ├── network.tf                 # VPC, Subnets y Route Tables.
│   ├── outputs.tf                 # Salidas en la terminal de recursos creados.
│   ├── providers.tf               # Configuración del provider AWS.
│   ├── security.tf                # Security Groups limitados por IP.
│   ├── storage.tf                 # S3 Buckets con Block Public Access.
│   ├── streaming.tf               # Kinesis y configuración de Lambda.
│   ├── terraform.tfvars           # (Ignorado por Git) Secretos e IPs.
│   └── variables.tf               # Variables de entorno de la nube.
├── scripts/
│   ├── bronze_to_silver.py        # PySpark: Limpieza y formato Parquet.
│   ├── ingest_to_bronze.py        # Python/Boto3: Carga cruda a S3.
│   ├── lambda_iot.py              # Función Lambda para eventos de Kinesis.
│   ├── silver_to_gold.py          # PySpark: Modelo Dimensional (Star Schema).
│   └── simulator.py               # Generador de eventos de telemetría IoT.
├── sql/
│   ├── 01_init_postgre.sql        # DDL del sistema legacy transaccional.
│   ├── 02_init_redshift.sql       # DDL del Data Warehouse.
│   └── 03_copy_redshift.sql       # Comandos COPY optimizados para Parquet.
├── src/  
│   ├── catalogo.csv               # Dataset de productos.
│   ├── clientes.csv               # Dataset de clientes.
│   ├── diccionario_datos.csv      # Diccionario de datos.
│   ├── entregas.csv               # Dataset de entregas.
│   ├── pedidos.csv                # Dataset de pedidos.
│   └── sensores.csv               # Dataset de sensores.
├── tests/
│   └── test_lambda_iot.py         # Tests para la función Lambda de streaming.
├── utils/
│   └── requirements.txt           # Dependencias de Python para los scripts.
├── destroy.sh                     # Script de destrucción segura de recursos.
└── run_pipeline.sh                # MASTER SCRIPT: Automatización total del despliegue.
```

---

## 🧠 Decisiones Arquitectónicas y Técnicas

1.  **Redshift Serverless vs Clúster Aprovisionado (`ra3` / `dc2`):**
    *   *Decisión:* Se optó por Redshift Serverless.
    *   *Justificación:* Para un entorno de desarrollo/batch donde las consultas no ocurren 24/7, el modelo aprovisionado quema presupuesto inútilmente. Serverless escala a cero cuando no se usa, reduciendo los costos dramáticamente sin sacrificar el rendimiento analítico.
2.  **Manejo de Incompatibilidades Parquet-Redshift (Error 15007):**
    *   *Decisión:* El esquema de Redshift en la tabla de hechos utiliza `FLOAT8` en lugar del clásico `NUMERIC(10,2)`.
    *   *Justificación:* Spark escribe los decimales por defecto como `DOUBLE` en el formato Parquet. Forzar `NUMERIC` en Redshift genera un error de incompatibilidad de metadatos (`15007`). El mapeo a `FLOAT8` asegura una carga de datos a velocidad nativa con el comando `COPY`.
3.  **Filosofía UNIX en la Orquestación:**
    *   *Decisión:* El script maestro (`run_pipeline.sh`) usa Bash para hacer *polling* del estado del DAG en Airflow usando utilidades de texto (`grep`, `awk`) en lugar de depender enteramente de hooks complejos de Python.
    *   *Justificación:* Desacopla la infraestructura del código de la aplicación. Permite extraer endpoints y credenciales de Terraform de forma dinámica en tiempo de ejecución para inyectarlos en SQL y Airflow.
4.  **DynamoDB vs Relacional para Eventos IoT:**
    *   *Decisión:* Las lecturas críticas de temperatura se guardan en DynamoDB.
    *   *Justificación:* La naturaleza impredecible y el alto volumen del streaming IoT requieren una base de datos *schema-less* con baja latencia de escritura.

---

## 🚀 Guía de Ejecución

### Prerrequisitos
*   AWS CLI configurado (`aws configure`).
*   Terraform `>= 1.5` instalado.
*   Apache Airflow local configurado (con `apache-airflow-providers-amazon`).
*   Python 3.10+ y `psql`.

### 1. Configuración de Secretos
Crea un archivo `infra/terraform.tfvars`:
```hcl
db_password = "TU_PASSWORD_AQUI"
my_ip       = "TU_IP_PUBLICA" # Para asegurar el Security Group
```

### 2. Ejecutar el Proyecto (Un solo comando)
Asegúrate de tener corriendo tu entorno local de Airflow (`airflow scheduler` y `airflow webserver`). Luego ejecuta:

```bash
chmod +x run_pipeline.sh
./run_pipeline.sh
```

**¿Qué hace este script?**
1.  Inicializa y aplica la infraestructura con Terraform.
2.  Extrae los endpoints de AWS y credenciales dinámicamente.
3.  Carga el esquema local en PostgreSQL y hace un volcado masivo de los CSV.
4.  Dispara el pipeline de Airflow y se queda monitoreando su estado.
    *   *Airflow sube los datos a Bronze -> Corre el Glue Crawler -> Transforma a Silver (Limpieza) -> Transforma a Gold (Star Schema).*
5.  Una vez Airflow termina con éxito, Bash retoma el control.
6.  Conecta con Redshift Serverless, inyecta el IAM Role generado dinámicamente, y ejecuta una carga masiva (`COPY`) de los datos en formato Parquet desde el bucket Gold.
7.  Pregunta si se desea iniciar la simulación de streaming IoT en *background*.

### 3. Visualización en AWS QuickSight
*   Conecta QuickSight a tu clúster de Redshift.
*   Genera dashboards analíticos usando el modelo en estrella (`fact_pedidos`, `dim_tiempo`, `dim_cliente`, `dim_producto`).

### 4. Destrucción del Entorno
Para evitar sorpresas en la facturación de AWS, el proyecto cuenta con un script de destrucción hermético.
```bash
chmod +x destroy.sh
./destroy.sh
```
*Nota: Este script vacía los buckets S3 de forma recursiva antes de invocar `terraform destroy` para evitar errores de eliminación por buckets no vacíos.*

### 5. Estrategia de Testing y Data Quality (Fail-Fast Architecture)
Una plataforma de datos sin validaciones es un riesgo para el negocio. Se implementaron dos niveles de pruebas automatizadas:

*   **Data Quality (Capa Silver):** Se inyectaron *Assertions* mediante programación defensiva en el script de PySpark (`bronze_to_silver.py`). Antes de escribir en formato Parquet, el Job de AWS Glue verifica:
    *   Volumen de datos (Rechazo de tablas vacías).
    *   Integridad Referencial (Rechazo de `id_pedido`, `id_cliente`, etc., que vengan nulos).
    *   Lógica de Negocio (Rechazo de pedidos con montos menores o iguales a cero).
    *   *Resultado:* Si los CSV de origen vienen corruptos, el Job de Glue falla intencionalmente, Airflow marca el DAG en rojo y se detiene la propagación de la corrupción hacia el Data Warehouse.

*   **Unit Testing (Capa Lambda / Streaming):** Se implementó una suite de pruebas para el código de ingesta IoT usando `pytest`. Para evitar llamadas a la red durante los tests y no generar costos en AWS, se utilizó la librería `moto` para levantar un servidor *Mock* de DynamoDB en memoria. Esto permite simular cargas útiles (*payloads*) en Base64 desde Kinesis y verificar que la lógica de filtrado de anomalías (`TEMP_CRITICA`) funciona de manera determinista al 100% en local.