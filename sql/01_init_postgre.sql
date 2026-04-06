-- =================================================================
-- SCRIPT DE INICIALIZACIÓN - SISTEMA LEGACY (POSTGRES)
-- =================================================================

-- 1. TABLA: clientes
CREATE TABLE clientes (
    id_cliente VARCHAR(10) PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    zona VARCHAR(50),
    tipo_cliente VARCHAR(50)
);

-- 2. TABLA: catalogo
CREATE TABLE catalogo (
    id_producto VARCHAR(10) PRIMARY KEY,
    categoria VARCHAR(50),
    precio NUMERIC(10,2) NOT NULL,
    tipo_entrega VARCHAR(50)
);

-- 3. TABLA: pedidos
-- Nota de Linus: Las Foreign Keys están comentadas a propósito 
-- para permitir la inserción de los CSVs de muestra inconsistentes.
-- Limpiaremos esta basura analítica en la capa Silver del Data Lake.
CREATE TABLE pedidos (
    id_pedido VARCHAR(10) PRIMARY KEY,
    id_cliente VARCHAR(10) NOT NULL,
    id_producto VARCHAR(10) NOT NULL,
    fecha TIMESTAMP NOT NULL,
    monto NUMERIC(10,2),
    estado VARCHAR(50)
);

-- 4. TABLA: entregas
CREATE TABLE entregas (
    id_pedido VARCHAR(10) PRIMARY KEY,
    hora_programada TIMESTAMP,
    hora_real TIMESTAMP,
    zona VARCHAR(50),
    conductor VARCHAR(20),
    vehiculo VARCHAR(20)
);
