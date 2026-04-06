# 🗄️ Modelo de Datos - LogiData S.A.S.

## 1. Modelo Analítico Dimensional (Capa Gold / Redshift)
Este es el modelo final consumido por Amazon QuickSight. Se diseñó bajo la metodología **Kimball (Esquema en Estrella / Star Schema)**, optimizado para agregaciones rápidas y cruces de dimensiones en el Data Warehouse.

### Diagrama Entidad-Relación (ERD)

```mermaid
erDiagram
    fact_pedidos {
        VARCHAR(10) id_pedido PK
        VARCHAR(10) id_cliente FK
        VARCHAR(10) id_producto FK
        TIMESTAMP fecha FK
        FLOAT8 monto
        VARCHAR(50) estado
        VARCHAR(50) zona_entrega
        VARCHAR(20) conductor
        VARCHAR(20) vehiculo
        FLOAT8 tiempo_entrega_minutos "Métrica Calculada"
    }

    dim_cliente {
        VARCHAR(10) id_cliente PK
        VARCHAR(100) nombre
        VARCHAR(50) zona
        VARCHAR(50) tipo_cliente
    }

    dim_producto {
        VARCHAR(10) id_producto PK
        VARCHAR(50) categoria
        FLOAT8 precio
        VARCHAR(50) tipo_entrega
    }

    dim_tiempo {
        TIMESTAMP fecha PK
        INTEGER anio
        INTEGER mes
        INTEGER dia
        INTEGER hora
        INTEGER dia_semana
    }

    dim_cliente ||--o{ fact_pedidos : "realiza"
    dim_producto ||--o{ fact_pedidos : "contiene"
    dim_tiempo ||--o{ fact_pedidos : "ocurre_en"
```

### Diccionario de Datos (Star Schema)

#### Tabla: `fact_pedidos` (Hechos)
Contiene las métricas de negocio transaccionales. Unifica los datos de creación de pedido y su entrega final.
*   **id_pedido (PK):** Identificador único del pedido.
*   **id_cliente (FK):** Referencia a `dim_cliente`.
*   **id_producto (FK):** Referencia a `dim_producto`.
*   **fecha (FK):** Referencia a `dim_tiempo` (Momento en que se hizo el pedido).
*   **monto:** Valor total del pedido (Dólares). Tipo `FLOAT8` para compatibilidad Parquet.
*   **estado:** Estado actual (`CREADO`, `EN_DESPACHO`, `ENTREGADO`, `CANCELADO`).
*   **zona_entrega:** Zona real donde se entregó (Sur, Norte, etc.).
*   **conductor:** ID del conductor asignado.
*   **vehiculo:** Placa/ID del camión.
*   **tiempo_entrega_minutos:** *[Métrica Derivada en PySpark]* Diferencia matemática entre la `hora_real` de entrega y la `fecha` de creación del pedido. Vital para medir KPIs logísticos.

#### Tabla: `dim_tiempo` (Dimensión)
Generada dinámicamente en PySpark para evitar usar funciones de fecha complejas en las consultas de BI.
*   **fecha (PK):** El timestamp exacto.
*   **anio, mes, dia, hora:** Extraídos del timestamp para agrupaciones rápidas.
*   **dia_semana:** Índice del día (1 a 7) para medir la carga logística de fin de semana vs días hábiles.

#### Tabla: `dim_cliente` & `dim_producto` (Dimensiones)
*   **dim_cliente:** Atributos del comprador (`nombre`, `zona` de registro, `tipo_cliente` como Retail/Restaurante).
*   **dim_producto:** Catálogo (`categoria`, `precio` unitario, `tipo_entrega` prometida).

---

## 2. Modelo de Streaming / IoT (Capa Speed / DynamoDB)
Diseñado como una tabla NoSQL *Schema-less* de un solo tipo de entidad. Optimizado para inyección de alta frecuencia (Escritura veloz). Solo almacena anomalías de temperatura.

| Campo | Tipo DynamoDB | Descripción |
| :--- | :--- | :--- |
| **id** | String (PK) | UUID v4 generado por la Lambda para garantizar unicidad. |
| **vehiculo** | String | Identificador del camión (Ej. `V0426`). |
| **timestamp** | String | Hora exacta del reporte del sensor. |
| **temperatura** | Number | Temperatura del termostato en grados Celsius. Cast a `Decimal`. |
| **latitud** | Number | Coordenada GPS. Cast a `Decimal`. |
| **longitud** | Number | Coordenada GPS. Cast a `Decimal`. |

---

## 3. Modelo Operacional Legacy (PostgreSQL)
Este es el esquema altamente normalizado (3NF) que simula el sistema de origen de la empresa antes de nuestra intervención. Sirvió como fuente para la extracción (Ingesta) a la capa Bronze.

*   `clientes`: (id_cliente[PK], nombre, zona, tipo_cliente)
*   `catalogo`: (id_producto [PK], categoria, precio, tipo_entrega)
*   `pedidos`: (id_pedido [PK], id_cliente [FK], id_producto [FK], fecha, monto, estado)
*   `entregas`: (id_pedido [PK / FK], hora_programada, hora_real, zona, conductor, vehiculo)