#!/bin/bash

# --- CONFIGURACIÓN ---
set -e  # El script se detiene si un comando falla
export AIRFLOW_HOME=$(pwd)/airflow
PROJECT_DIR=$(pwd)
DB_USER="franky_admin"

echo "🚀 1. Levantando infraestructura con Terraform..."
terraform -chdir=infra init -upgrade
terraform -chdir=infra apply -auto-approve

echo "🔍 2. Extrayendo metadatos de la infraestructura..."
# Obtenemos endpoints dinámicamente
DB_HOST=$(terraform -chdir=infra output -raw postgres_endpoint | cut -d':' -f1)
REDSHIFT_HOST=$(terraform -chdir=infra output -raw redshift_endpoint | cut -d':' -f1)

# Buscamos el ARN del rol para Redshift
REDSHIFT_ROLE=$(aws iam list-roles --query "Roles[?contains(RoleName, 'redshift')].Arn" --output text)

# Extraemos la contraseña directamente de tu archivo de variables
export PGPASSWORD=$(grep 'db_password' infra/terraform.tfvars | cut -d'"' -f2)

echo "📦 3. Inicializando Base de Datos Transaccional (Postgres)..."
# Ejecuta el SQL de creación de tablas locales
psql -h $DB_HOST -U $DB_USER -d postgres -f sql/01_init_postgre.sql

# Carga masiva de los CSVs de origen
for tabla in clientes catalogo pedidos entregas; do
    echo "📥 Cargando $tabla..."
    psql -h $DB_HOST -U $DB_USER -d postgres -c "\copy $tabla FROM 'src/$tabla.csv' CSV HEADER"
done

echo "🌀 4. Disparando Orquestación en Apache Airflow..."
# Sincronizamos la conexión de AWS en Airflow por si acaso
export AIRFLOW_CONN_AWS_DEFAULT="aws://?region_name=us-east-1"

# Disparamos el DAG y capturamos el ID de la corrida
airflow dags trigger logidata_etl_pipeline

echo "--------------------------------------------------------------------------"
echo "⏳ MONITOREO AUTOMÁTICO DE AIRFLOW"
echo "--------------------------------------------------------------------------"

while true; do
    # 1. Obtenemos la tabla de runs y buscamos la primera fila de datos (después de la cabecera)
    # Usamos 'head -n 3 | tail -n 1' para agarrar la ejecución más reciente
    ULTIMA_RUN=$(airflow dags list-runs logidata_etl_pipeline | grep "logidata_etl_pipeline" | head -n 1)

    # 2. Extraemos el estado. En tu salida, el estado está rodeado por '|'
    # Usamos awk con el separador '|' para ir directos a la columna 3
    STATE=$(echo "$ULTIMA_RUN" | awk -F'|' '{print $3}' | xargs) # xargs quita espacios en blanco

    if [ "$STATE" == "success" ]; then
        echo "✅ Airflow terminó con éxito. Continuando a Redshift..."
        break
    elif [ "$STATE" == "failed" ]; then
        echo "❌ ERROR: El pipeline de Airflow falló. Revisa http://localhost:8080"
        exit 1
    elif [ "$STATE" == "running" ] || [ "$STATE" == "queued" ]; then
        echo "🕒 Estado actual: [$STATE]... esperando 30 segundos."
    else
        echo "⏳ Preparando motores... (Estado: $STATE)"
    fi
    sleep 30
done

echo "🏛️ 5. Configurando Data Warehouse (Redshift)..."
# Paso 2 del Módulo 7: Crear el modelo en estrella
psql -h $REDSHIFT_HOST -p 5439 -U $DB_USER -d analytics -f sql/02_init_redshift.sql

echo "📥 6. Ejecutando carga masiva (COPY) a Redshift..."
# Reemplazamos el placeholder del ARN en tu archivo SQL y lo ejecutamos
sed "s|TU_IAM_ROLE_ARN|$REDSHIFT_ROLE|g" sql/03_copy_redshift.sql > /tmp/copy_exec.sql
psql -h $REDSHIFT_HOST -p 5439 -U $DB_USER -d analytics -f /tmp/copy_exec.sql
rm /tmp/copy_exec.sql

echo "✅ PROCESO COMPLETADO EXITOSAMENTE"
echo "📊 Los datos ya están disponibles en Redshift para QuickSight."

# --- SECCIÓN DE STREAMING (Opcional) ---
read -p "¿Lanzar simulador de sensores IoT? (s/n): " RUN_IOT
if [ "$RUN_IOT" == "s" ]; then
    echo "📡 Simulador iniciado en background..."
    python3 scripts/simulator.py &
fi
