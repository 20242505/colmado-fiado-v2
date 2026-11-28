-- =====================================================================
-- Sistema para colmados (fiado y reposición inteligente)
-- Esquema de base de datos COMPLETO del sistema (SQL Server / Azure SQL).
-- Responsable del diseño: Eddian Hernández.
--
-- Este archivo es la FUENTE DE VERDAD de la base de datos. Todos los
-- servicios (fiado, inventario/ventas/proveedores, cierre/usuarios) se
-- conectan a esta misma base y NO crean tablas por su cuenta.
--
-- Convenciones:
--   * Nombres en español, minúsculas y con guion bajo.
--   * Llave primaria: id_<tabla en singular>, autoincremental (IDENTITY).
--   * Montos de dinero: DECIMAL(12,2).
--   * Textos: NVARCHAR (acepta tildes y ñ).
--   * Fechas con hora: DATETIME2 guardadas en UTC (SYSUTCDATETIME()).
--   * Verdadero/falso: BIT (1 = sí, 0 = no).
--
-- Se ejecuta con sqlcmd (ver db/cargar_base.ps1). "GO" separa lotes:
-- SQL Server exige que CREATE VIEW vaya solo en su lote.
--
-- ATENCIÓN: el script borra las tablas si ya existen, para poder
-- recrear la base desde cero en desarrollo. No correr en producción.
-- =====================================================================

DROP VIEW IF EXISTS vista_saldos_clientes;
-- Orden: primero las tablas que apuntan a otras, al final las apuntadas.
DROP TABLE IF EXISTS cierres_diarios, gastos, pagos_proveedor, detalle_compra,
    compras, proveedores, abonos, detalle_venta, ventas, productos,
    categorias, clientes, usuarios, roles, configuracion;
GO

-- ---------------------------------------------------------------------
-- 1. CONFIGURACIÓN
-- Valores que el dueño puede ajustar sin tocar el código
-- (por ejemplo: límite de crédito inicial y días para considerar atraso).
-- ---------------------------------------------------------------------
CREATE TABLE configuracion (
    clave               NVARCHAR(50)  NOT NULL PRIMARY KEY,
    valor               NVARCHAR(200) NOT NULL,
    descripcion         NVARCHAR(250) NULL,
    fecha_actualizacion DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);

-- ---------------------------------------------------------------------
-- 2. USUARIOS Y ROLES
-- Dos roles: 'dueno' (todo) y 'empleado' (permisos limitados).
-- ---------------------------------------------------------------------
CREATE TABLE roles (
    id_rol      INT IDENTITY(1,1) PRIMARY KEY,
    nombre      NVARCHAR(30)  NOT NULL UNIQUE,
    descripcion NVARCHAR(200) NULL
);

CREATE TABLE usuarios (
    id_usuario     INT IDENTITY(1,1) PRIMARY KEY,
    nombre         NVARCHAR(100) NOT NULL,
    nombre_usuario NVARCHAR(50)  NOT NULL UNIQUE,
    clave_hash     NVARCHAR(255) NOT NULL,          -- el módulo de login define el algoritmo
    id_rol         INT           NOT NULL REFERENCES roles (id_rol),
    activo         BIT           NOT NULL DEFAULT 1,
    fecha_creacion DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX ix_usuarios_id_rol ON usuarios (id_rol);

-- ---------------------------------------------------------------------
-- 3. CLIENTES (fiado)
-- El SALDO no se guarda: se calcula como
--   suma de ventas fiadas - suma de abonos  (ver vista_saldos_clientes).
-- Así nunca hay un saldo "desactualizado".
-- ---------------------------------------------------------------------
CREATE TABLE clientes (
    id_cliente     INT IDENTITY(1,1) PRIMARY KEY,
    nombre         NVARCHAR(100) NOT NULL,
    cedula         NVARCHAR(13)  NULL,              -- opcional: 000-0000000-0
    telefono       NVARCHAR(20)  NULL,
    direccion      NVARCHAR(200) NULL,
    limite_credito DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (limite_credito >= 0),
    activo         BIT           NOT NULL DEFAULT 1,
    fecha_registro DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
-- Cédula única, pero solo entre los que la tienen: en SQL Server un UNIQUE
-- normal solo permite UN valor NULL, por eso se usa un índice filtrado.
CREATE UNIQUE INDEX ux_clientes_cedula ON clientes (cedula) WHERE cedula IS NOT NULL;
-- La intercalación por defecto no distingue mayúsculas: buscar "maria" encuentra "María".
CREATE INDEX ix_clientes_nombre   ON clientes (nombre);
CREATE INDEX ix_clientes_telefono ON clientes (telefono);

-- ---------------------------------------------------------------------
-- 4. INVENTARIO
-- existencia_minima: cuando existencia <= existencia_minima,
-- el módulo de inventario genera la alerta de reposición.
-- ---------------------------------------------------------------------
CREATE TABLE categorias (
    id_categoria INT IDENTITY(1,1) PRIMARY KEY,
    nombre       NVARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE productos (
    id_producto       INT IDENTITY(1,1) PRIMARY KEY,
    codigo            NVARCHAR(30)  NOT NULL UNIQUE,
    nombre            NVARCHAR(100) NOT NULL,
    id_categoria      INT           NOT NULL REFERENCES categorias (id_categoria),
    precio_compra     DECIMAL(12,2) NOT NULL CHECK (precio_compra >= 0),
    precio_venta      DECIMAL(12,2) NOT NULL CHECK (precio_venta >= 0),
    existencia        INT           NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    existencia_minima INT           NOT NULL DEFAULT 0 CHECK (existencia_minima >= 0),
    activo            BIT           NOT NULL DEFAULT 1
);
CREATE INDEX ix_productos_nombre       ON productos (nombre);
CREATE INDEX ix_productos_id_categoria ON productos (id_categoria);

-- ---------------------------------------------------------------------
-- 5. VENTAS (de contado y a fiado)
-- tipo = 'contado' -> el cliente es opcional.
-- tipo = 'fiado'   -> el cliente es obligatorio.
-- excede_limite = 1 solo si el dueño autorizó pasar el límite;
-- en ese caso autorizada_por guarda QUIÉN autorizó.
-- ---------------------------------------------------------------------
CREATE TABLE ventas (
    id_venta       INT IDENTITY(1,1) PRIMARY KEY,
    fecha          DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    tipo           NVARCHAR(10)  NOT NULL CHECK (tipo IN ('contado', 'fiado')),
    id_cliente     INT           NULL REFERENCES clientes (id_cliente),
    id_usuario     INT           NOT NULL REFERENCES usuarios (id_usuario),
    total          DECIMAL(12,2) NOT NULL CHECK (total >= 0),
    excede_limite  BIT           NOT NULL DEFAULT 0,
    autorizada_por INT           NULL REFERENCES usuarios (id_usuario),
    nota           NVARCHAR(250) NULL,
    CONSTRAINT ck_ventas_fiado_con_cliente
        CHECK (tipo = 'contado' OR id_cliente IS NOT NULL),
    CONSTRAINT ck_ventas_excepcion_autorizada
        CHECK (excede_limite = 0 OR autorizada_por IS NOT NULL)
);
CREATE INDEX ix_ventas_fecha      ON ventas (fecha);
CREATE INDEX ix_ventas_id_cliente ON ventas (id_cliente);
CREATE INDEX ix_ventas_tipo       ON ventas (tipo);

CREATE TABLE detalle_venta (
    id_detalle_venta INT IDENTITY(1,1) PRIMARY KEY,
    id_venta         INT           NOT NULL REFERENCES ventas (id_venta) ON DELETE CASCADE,
    id_producto      INT           NOT NULL REFERENCES productos (id_producto),
    cantidad         INT           NOT NULL CHECK (cantidad > 0),
    precio_unitario  DECIMAL(12,2) NOT NULL CHECK (precio_unitario >= 0),
    subtotal         DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0)
);
CREATE INDEX ix_detalle_venta_id_venta    ON detalle_venta (id_venta);
CREATE INDEX ix_detalle_venta_id_producto ON detalle_venta (id_producto);

-- ---------------------------------------------------------------------
-- 6. ABONOS (pagos del cliente a su cuenta de fiado)
-- Se aplican al saldo general del cliente (no a una venta en particular).
-- ---------------------------------------------------------------------
CREATE TABLE abonos (
    id_abono   INT IDENTITY(1,1) PRIMARY KEY,
    id_cliente INT           NOT NULL REFERENCES clientes (id_cliente),
    id_usuario INT           NOT NULL REFERENCES usuarios (id_usuario),
    fecha      DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    monto      DECIMAL(12,2) NOT NULL CHECK (monto > 0),
    nota       NVARCHAR(250) NULL
);
CREATE INDEX ix_abonos_id_cliente ON abonos (id_cliente);
CREATE INDEX ix_abonos_fecha      ON abonos (fecha);

-- ---------------------------------------------------------------------
-- 7. PROVEEDORES, COMPRAS Y PAGOS A PROVEEDORES
-- estado_pago se actualiza según los pagos registrados.
-- fecha_vencimiento sirve para los recordatorios de pago.
-- ---------------------------------------------------------------------
CREATE TABLE proveedores (
    id_proveedor INT IDENTITY(1,1) PRIMARY KEY,
    nombre       NVARCHAR(100) NOT NULL,
    contacto     NVARCHAR(100) NULL,
    telefono     NVARCHAR(20)  NULL,
    activo       BIT           NOT NULL DEFAULT 1
);
CREATE INDEX ix_proveedores_nombre ON proveedores (nombre);

CREATE TABLE compras (
    id_compra         INT IDENTITY(1,1) PRIMARY KEY,
    id_proveedor      INT           NOT NULL REFERENCES proveedores (id_proveedor),
    id_usuario        INT           NOT NULL REFERENCES usuarios (id_usuario),
    fecha             DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    total             DECIMAL(12,2) NOT NULL CHECK (total >= 0),
    estado_pago       NVARCHAR(10)  NOT NULL DEFAULT 'pendiente'
                      CHECK (estado_pago IN ('pendiente', 'parcial', 'pagada')),
    fecha_vencimiento DATE          NULL
);
CREATE INDEX ix_compras_id_proveedor      ON compras (id_proveedor);
CREATE INDEX ix_compras_estado_pago       ON compras (estado_pago);
CREATE INDEX ix_compras_fecha_vencimiento ON compras (fecha_vencimiento);

CREATE TABLE detalle_compra (
    id_detalle_compra INT IDENTITY(1,1) PRIMARY KEY,
    id_compra         INT           NOT NULL REFERENCES compras (id_compra) ON DELETE CASCADE,
    id_producto       INT           NOT NULL REFERENCES productos (id_producto),
    cantidad          INT           NOT NULL CHECK (cantidad > 0),
    costo_unitario    DECIMAL(12,2) NOT NULL CHECK (costo_unitario >= 0),
    subtotal          DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0)
);
CREATE INDEX ix_detalle_compra_id_compra   ON detalle_compra (id_compra);
CREATE INDEX ix_detalle_compra_id_producto ON detalle_compra (id_producto);

CREATE TABLE pagos_proveedor (
    id_pago_proveedor INT IDENTITY(1,1) PRIMARY KEY,
    id_compra         INT           NOT NULL REFERENCES compras (id_compra),
    id_usuario        INT           NOT NULL REFERENCES usuarios (id_usuario),
    fecha             DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    monto             DECIMAL(12,2) NOT NULL CHECK (monto > 0),
    nota              NVARCHAR(250) NULL
);
CREATE INDEX ix_pagos_proveedor_id_compra ON pagos_proveedor (id_compra);
CREATE INDEX ix_pagos_proveedor_fecha     ON pagos_proveedor (fecha);

-- ---------------------------------------------------------------------
-- 8. GASTOS
-- Separa el dinero del negocio del de la casa (problema 3):
-- tipo = 'negocio' (luz, transporte...) o 'casa' (lo que sale para la familia).
-- ---------------------------------------------------------------------
CREATE TABLE gastos (
    id_gasto    INT IDENTITY(1,1) PRIMARY KEY,
    id_usuario  INT           NOT NULL REFERENCES usuarios (id_usuario),
    fecha       DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    descripcion NVARCHAR(200) NOT NULL,
    tipo        NVARCHAR(10)  NOT NULL DEFAULT 'negocio' CHECK (tipo IN ('negocio', 'casa')),
    monto       DECIMAL(12,2) NOT NULL CHECK (monto > 0)
);
CREATE INDEX ix_gastos_fecha ON gastos (fecha);

-- ---------------------------------------------------------------------
-- 9. CIERRES DIARIOS
-- Una fila por día. Guarda la "foto" del día para que el dueño la revise
-- aunque no haya estado presente (problema 4).
-- ---------------------------------------------------------------------
CREATE TABLE cierres_diarios (
    id_cierre            INT IDENTITY(1,1) PRIMARY KEY,
    fecha                DATE          NOT NULL UNIQUE,
    id_usuario           INT           NOT NULL REFERENCES usuarios (id_usuario),
    total_ventas_contado DECIMAL(12,2) NOT NULL DEFAULT 0,
    total_ventas_fiado   DECIMAL(12,2) NOT NULL DEFAULT 0,
    total_abonos         DECIMAL(12,2) NOT NULL DEFAULT 0,
    total_gastos         DECIMAL(12,2) NOT NULL DEFAULT 0,
    costo_mercancia      DECIMAL(12,2) NOT NULL DEFAULT 0,
    ganancia             DECIMAL(12,2) NOT NULL DEFAULT 0,
    efectivo_esperado    DECIMAL(12,2) NOT NULL DEFAULT 0,
    efectivo_contado     DECIMAL(12,2) NULL,
    diferencia           DECIMAL(12,2) NULL,
    observaciones        NVARCHAR(250) NULL,
    fecha_registro       DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- ---------------------------------------------------------------------
-- 10. VISTA DE SALDOS
-- Saldo de cada cliente = ventas fiadas - abonos.
-- La pueden usar el cierre diario y los reportes sin repetir el cálculo.
-- ---------------------------------------------------------------------
CREATE VIEW vista_saldos_clientes AS
SELECT c.id_cliente,
       c.nombre,
       c.limite_credito,
       COALESCE(f.total_fiado, 0)                                AS total_fiado,
       COALESCE(a.total_abonado, 0)                              AS total_abonado,
       COALESCE(f.total_fiado, 0) - COALESCE(a.total_abonado, 0) AS saldo,
       f.primer_fiado,
       a.ultimo_abono
FROM clientes c
LEFT JOIN (SELECT id_cliente, SUM(total) AS total_fiado, MIN(fecha) AS primer_fiado
           FROM ventas WHERE tipo = 'fiado' GROUP BY id_cliente) f
       ON f.id_cliente = c.id_cliente
LEFT JOIN (SELECT id_cliente, SUM(monto) AS total_abonado, MAX(fecha) AS ultimo_abono
           FROM abonos GROUP BY id_cliente) a
       ON a.id_cliente = c.id_cliente;
GO
