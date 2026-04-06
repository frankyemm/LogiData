# 🏛️ Arquitectura del Proyecto LogiData S.A.S.

El siguiente diagrama representa la topología de la Plataforma de Datos Moderna, implementando una **Arquitectura Lambda** (flujos Batch y Streaming separados) integrada con un **Data Lakehouse** (S3 + Redshift).

```mermaid
flowchart TD
    %% Estilos de Nodos
    classDef aws fill:#FF9900,stroke:#232F3E,stroke-width:2px,color:black;
    classDef storage fill:#3F8624,stroke:#232F3E,stroke-width:2px,color:white;
    classDef process fill:#00A4A6,stroke:#232F3E,stroke-width:2px,color:white;
    classDef onprem fill:#5A6B86,stroke:#232F3E,stroke-width:2px,color:white;
    classDef orchestration fill:#E83E8C,stroke:#232F3E,stroke-width:2px,color:white;

    %% 1. Sistemas de Origen (Fuentes)
    subgraph Fuentes ["1. Sistemas de Origen"]
        CSV["Archivos CSV Locales"]:::onprem
        SIM["Simulador IoT Python"]:::onprem
    end

    %% 2. Base de Datos Operacional (Legacy)
    subgraph Legacy["2. Sistema Transaccional (AWS RDS)"]
        RDS[(PostgreSQL)]:::aws
    end

    %% 3. Ingesta
    subgraph Ingesta ["3. Ingesta de Datos"]
        Boto3["Script Python boto3"]:::process
        KDS[Kinesis Data Streams]:::aws
    end

    %% 4. Data Lakehouse (S3 + Redshift)
    subgraph Lakehouse["4. Capas del Data Lakehouse (AWS S3)"]
        BRONZE[("S3 Bronze <br/> Raw CSV")]:::storage
        SILVER[("S3 Silver <br/> Clean Parquet")]:::storage
        GOLD[("S3 Gold <br/> Star Schema Parquet")]:::storage
    end

    %% 5. Procesamiento (AWS Glue & Lambda)
    subgraph Procesamiento ["5. Cómputo / Transformación"]
        CRAWLER["Glue Crawler <br/> Data Catalog"]:::process
        GLUE1["Glue Job <br/> PySpark: Bronze -> Silver"]:::process
        GLUE2["Glue Job <br/> PySpark: Silver -> Gold"]:::process
        LAMBDA["AWS Lambda <br/> Filtrado IoT"]:::process
    end

    %% 6. Serving Layer (Data Warehouse & NoSQL)
    subgraph Serving["6. Capa de Servicio / Almacenamiento Final"]
        DYNAMO[("DynamoDB <br/> Alertas IoT")]:::aws
        REDSHIFT[("Redshift Serverless <br/> Data Warehouse")]:::aws
    end

    %% 7. Consumo (BI)
    subgraph BI ["7. Consumo"]
        QS[Amazon QuickSight]:::aws
    end

    %% 8. Orquestación e IaC
    subgraph Control ["8. Orquestación e Infraestructura"]
        AIRFLOW((Apache Airflow)):::orchestration
        TERRAFORM{Terraform IaC}:::onprem
    end

    %% --- RELACIONES (FLUJO BATCH) ---
    CSV -- "1. Seed Inicial" --> RDS
    RDS -- "2. Extracción Diaria" --> Boto3
    Boto3 -- "3. Upload" --> BRONZE
    BRONZE -. "Descubre Metadatos" .-> CRAWLER
    CRAWLER -. "Actualiza" .-> GLUE1
    BRONZE -- "4. Lectura" --> GLUE1
    GLUE1 -- "5. Limpieza/Parquet" --> SILVER
    SILVER -- "6. Lectura" --> GLUE2
    GLUE2 -- "7. Modelo Kimball" --> GOLD
    GOLD -- "8. COPY (Masivo)" --> REDSHIFT
    REDSHIFT -- "9. Dashboards" --> QS

    %% --- RELACIONES (FLUJO STREAMING / KAPPA) ---
    SIM -- "A. Eventos GPS/Temp (Tiempo Real)" --> KDS
    KDS -- "B. Trigger" --> LAMBDA
    LAMBDA -- "C. Filtra TEMP_CRITICA" --> DYNAMO

    %% --- RELACIONES DE ORQUESTACIÓN ---
    AIRFLOW -. "Orquesta Flujo Batch" .-> Boto3
    AIRFLOW -. "Dispara" .-> CRAWLER
    AIRFLOW -. "Dispara" .-> GLUE1
    AIRFLOW -. "Dispara" .-> GLUE2
```

## 🧩 Descripción de Componentes

### 🔄 Flujo Batch (Pipeline Analítica Transaccional)
1. **Extracción (Ingesta):** Un script orquestado en Python (`ingest_to_bronze.py`) extrae el estado de la base transaccional legada en RDS y lo aterriza en `S3 Bronze` sin mutaciones.
2. **Catálogo de Datos:** AWS Glue Crawler escanea `Bronze` y cataloga los esquemas implícitos.
3. **Limpieza (Silver):** PySpark (`bronze_to_silver.py`) elimina duplicados, normaliza zonas horarias y guarda la salida de manera tabular/columnar usando compresión **Snappy Parquet**.
4. **Modelado (Gold):** PySpark (`silver_to_gold.py`) lee la capa Silver y genera un modelo de **Estrella (Star Schema)** (Dimensiones: Tiempo, Cliente, Producto. Hechos: Pedidos).
5. **Servicio (Redshift):** Usando el comando nativo `COPY` y Roles IAM, el Data Warehouse importa la capa Gold a velocidad masiva (`FLOAT8` casting) para alimentar Amazon QuickSight.

### ⚡ Flujo Streaming (Arquitectura Kappa - IoT)
1. **Ingesta:** El simulador inyecta métricas a un *shard* de Kinesis.
2. **Procesamiento de Eventos:** AWS Lambda se dispara de manera reactiva, decodificando la carga Base64.
3. **Almacenamiento Rápido:** Si la lectura indica anomalía térmica (`TEMP_CRITICA`), se persiste en DynamoDB (Partition Key: UUID) para alertamiento operativo de baja latencia.

### ⚙️ Automatización (El Cerebro)
*   **Apache Airflow:** Ejecuta DAGs planificados que garantizan la estricta dependencia de tareas (Ingesta -> Catálogo -> Silver -> Gold).
*   **Bash Maestro (`run_pipeline.sh`):** Une el ciclo de vida del código uniendo Terraform, SQL y Airflow de manera determinista mediante inyección dinámica de credenciales vía `sed` y `awk`.