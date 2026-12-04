-- =====================================================================
-- Datos de ejemplo: "Colmado Don Rafael" (Santo Domingo Este).
-- Correr DESPUÉS de schema.sql, sobre una base recién creada.
-- (SQL Server / Azure SQL. Los textos llevan N'...' para guardar tildes y ñ.)
--
-- Las fechas se calculan desde la hora actual (UTC), así los atrasos
-- siempre se ven igual sin importar el día en que se cargue el seed.
--
-- Configuración usada: límite inicial RD$1,000.00 y 15 días para atraso.
--
-- Resumen de clientes (saldo = fiado - abonos):
--   1 María Rosario      saldo   144.00  límite 3000  al día (abonó hace 3 días)
--   2 José Peña          saldo   620.00  límite 2000  ATRASO (último abono hace 25 días)
--   3 Ana Lucía Familia  saldo   650.00  límite 1500  ATRASO (nunca abonó, primer fiado hace 30 días)
--   4 Ramón Batista      saldo 1,140.00  límite 1000  PASÓ SU LÍMITE (el dueño autorizó la excepción)
--   5 Carmen Polanco     saldo     0.00  límite 1000  pagó todo
--   6 Luis Germán        saldo   405.00  límite 2500  al día (fiado hace 4 días)
--   7 Yesenia Mota       saldo   491.00  límite 1200  ATRASO (último abono hace 50 días)
--   8 Félix Almonte      saldo     0.00  límite 1000  cliente nuevo, sin movimientos
--   9 Rosa Jiménez       saldo   260.00  límite 1500  al día (abonó hace 10 días)
--  10 Juan Carlos Vargas saldo   205.00  límite 1500  al día (abonó hace 2 días)
--   Total fiado en la calle: RD$3,915.00
--
-- IDENTITY_INSERT ON permite poner los id a mano (para que los detalles
-- puedan referirse a ellos). SQL Server ajusta solo el contador después.
-- =====================================================================
SET NOCOUNT ON;

DECLARE @ahora DATETIME2 = SYSUTCDATETIME();

-- ---------------- Configuración ----------------
INSERT INTO configuracion (clave, valor, descripcion) VALUES
(N'limite_credito_inicial', N'1000.00', N'Límite de crédito (RD$) con que empieza todo cliente nuevo'),
(N'dias_para_atraso',       N'15',      N'Días sin abonar (con saldo pendiente) para considerar al cliente atrasado');

-- ---------------- Roles y usuarios ----------------
SET IDENTITY_INSERT roles ON;
INSERT INTO roles (id_rol, nombre, descripcion) VALUES
(1, N'dueno',    N'Dueño del colmado: acceso total, cambia límites y autoriza excepciones'),
(2, N'empleado', N'Cajero: vende y fía dentro del límite del cliente');
SET IDENTITY_INSERT roles OFF;

-- clave_hash: PBKDF2-SHA256 con sal (ver servicios/cierre_usuarios/app/servicios/servicio_usuarios.py).
-- Claves de demostración: rafael / rafael123 (dueño), kelvin / kelvin123 (empleado).
SET IDENTITY_INSERT usuarios ON;
INSERT INTO usuarios (id_usuario, nombre, nombre_usuario, clave_hash, id_rol) VALUES
(1, N'Rafael Cruz',     N'rafael', N'pbkdf2_sha256$200000$2f5886c6521549b71f137eded221b621$7f2151588677ac4eb6b84159a391dce1ab3753010a2eb23f28c3c66b858766ad', 1),
(2, N'Kelvin Martínez', N'kelvin', N'pbkdf2_sha256$200000$f5952b765b40ee7eaa35b51a63edd8c5$b0efd42bf0cceebcee57e7bfd0222cde940c823391d88c260a0b4d86d6ed5429', 2);
SET IDENTITY_INSERT usuarios OFF;

-- ---------------- Clientes ----------------
SET IDENTITY_INSERT clientes ON;
INSERT INTO clientes (id_cliente, nombre, cedula, telefono, direccion, limite_credito, fecha_registro) VALUES
(1,  N'María Rosario',      N'001-1234567-1', N'809-555-0101', N'C/ Duarte #12, Los Mina',    3000.00, DATEADD(DAY, -120, @ahora)),
(2,  N'José Peña',          N'001-2345678-2', N'809-555-0102', N'C/ 5 #8, Los Mina',          2000.00, DATEADD(DAY, -100, @ahora)),
(3,  N'Ana Lucía Familia',  N'402-3456789-3', N'829-555-0103', N'C/ Primera #33, Villa Faro', 1500.00, DATEADD(DAY, -60,  @ahora)),
(4,  N'Ramón Batista',      N'001-4567890-4', N'809-555-0104', N'Callejón 2 #4, Los Mina',    1000.00, DATEADD(DAY, -90,  @ahora)),
(5,  N'Carmen Polanco',     N'001-5678901-5', N'849-555-0105', N'C/ Duarte #40, Los Mina',    1000.00, DATEADD(DAY, -80,  @ahora)),
(6,  N'Luis Germán',        N'402-6789012-6', N'829-555-0106', N'Av. Venezuela #101',         2500.00, DATEADD(DAY, -45,  @ahora)),
(7,  N'Yesenia Mota',       N'001-7890123-7', N'809-555-0107', N'C/ Segunda #7, Villa Faro',  1200.00, DATEADD(DAY, -150, @ahora)),
(8,  N'Félix Almonte',      NULL,             N'849-555-0108', N'C/ 5 #20, Los Mina',         1000.00, DATEADD(DAY, -1,   @ahora)),
(9,  N'Rosa Jiménez',       N'402-8901234-9', N'809-555-0109', N'C/ Primera #2, Villa Faro',  1500.00, DATEADD(DAY, -70,  @ahora)),
(10, N'Juan Carlos Vargas', N'001-9012345-0', N'829-555-0110', N'C/ Duarte #77, Los Mina',    1500.00, DATEADD(DAY, -30,  @ahora));
SET IDENTITY_INSERT clientes OFF;

-- ---------------- Categorías ----------------
SET IDENTITY_INSERT categorias ON;
INSERT INTO categorias (id_categoria, nombre) VALUES
(1, N'Abarrotes'), (2, N'Bebidas'), (3, N'Lácteos y huevos'), (4, N'Embutidos'),
(5, N'Limpieza'), (6, N'Higiene personal'), (7, N'Panadería y galletas'), (8, N'Víveres');
SET IDENTITY_INSERT categorias OFF;

-- ---------------- Productos (30) ----------------
-- Los productos 17, 19 y 25 están por debajo de su existencia mínima
-- (sirven para probar la alerta de reposición del módulo de inventario).
SET IDENTITY_INSERT productos ON;
INSERT INTO productos (id_producto, codigo, nombre, id_categoria, precio_compra, precio_venta, existencia, existencia_minima) VALUES
(1,  N'ARZ-001', N'Arroz selecto 1 lb',           1,  32.00,  40.00, 120, 30),
(2,  N'HAB-001', N'Habichuelas rojas 1 lb',       1,  60.00,  75.00,  40, 15),
(3,  N'ACE-001', N'Aceite vegetal 32 oz',         1, 210.00, 250.00,  18,  6),
(4,  N'AZU-001', N'Azúcar crema 1 lb',            1,  30.00,  38.00,  80, 20),
(5,  N'SAL-001', N'Sal 1 lb',                     1,  12.00,  18.00,  30,  8),
(6,  N'PAS-001', N'Espaguetis 400 g',             1,  35.00,  45.00,  50, 12),
(7,  N'EMB-001', N'Salami 1 lb',                  4, 120.00, 150.00,  15,  5),
(8,  N'HUE-001', N'Huevo (unidad)',               3,   7.00,   9.00, 180, 60),
(9,  N'LEC-001', N'Leche entera 1 L',             3,  75.00,  90.00,  24, 10),
(10, N'QUE-001', N'Queso de freír 1 lb',          3, 160.00, 200.00,   8,  4),
(11, N'MAN-001', N'Mantequilla 1/2 lb',           3,  70.00,  90.00,  12,  4),
(12, N'PAN-001', N'Pan de agua (unidad)',         7,   4.00,   5.00, 100, 40),
(13, N'GAL-001', N'Galletas de soda',             7,  18.00,  25.00,  36, 10),
(14, N'REF-001', N'Refresco 2 L',                 2,  75.00,  95.00,  30, 10),
(15, N'AGU-001', N'Agua 500 ml',                  2,  12.00,  20.00,  48, 24),
(16, N'CER-001', N'Cerveza 650 ml',               2, 140.00, 175.00,  48, 24),
(17, N'JUG-001', N'Jugo en caja 1 L',             2,  70.00,  90.00,   3,  6),
(18, N'CAF-001', N'Café molido 8 oz',             1, 110.00, 135.00,  20,  8),
(19, N'MAL-001', N'Malta 12 oz',                  2,  35.00,  45.00,   4, 12),
(20, N'JAB-001', N'Jabón de cuaba',               5,  25.00,  35.00,  25,  8),
(21, N'DET-001', N'Detergente en polvo 500 g',    5,  70.00,  90.00,  15,  5),
(22, N'CLO-001', N'Cloro 1 galón',                5,  85.00, 110.00,  10,  4),
(23, N'PAP-001', N'Papel de baño (paquete de 4)', 6,  80.00, 100.00,  12,  6),
(24, N'PAS-002', N'Pasta dental',                 6,  65.00,  85.00,  10,  4),
(25, N'JAB-002', N'Jabón de baño',                6,  30.00,  40.00,   2,  6),
(26, N'SAR-001', N'Sardinas en lata',             1,  50.00,  65.00,  24,  8),
(27, N'SAL-002', N'Salsa de tomate 8 oz',         1,  25.00,  35.00,  30, 10),
(28, N'SOP-001', N'Sopita en cubo (paquete)',     1,  25.00,  35.00,  40, 10),
(29, N'PLA-001', N'Plátano (unidad)',             8,  15.00,  20.00,  60, 20),
(30, N'YUC-001', N'Yuca 1 lb',                    8,  20.00,  30.00,  25, 10);
SET IDENTITY_INSERT productos OFF;

-- ---------------- Ventas ----------------
-- Ventas 1 a 14: a fiado. Ventas 15 a 17: de contado.
SET IDENTITY_INSERT ventas ON;
INSERT INTO ventas (id_venta, fecha, tipo, id_cliente, id_usuario, total, excede_limite, autorizada_por, nota) VALUES
(1,  DATEADD(DAY,  -20, @ahora), N'fiado',   1,    2, 480.00, 0, NULL, NULL),
(2,  DATEADD(DAY,   -8, @ahora), N'fiado',   1,    2, 164.00, 0, NULL, NULL),
(3,  DATEADD(DAY,  -40, @ahora), N'fiado',   2,    1, 500.00, 0, NULL, NULL),
(4,  DATEADD(DAY,  -30, @ahora), N'fiado',   2,    2, 520.00, 0, NULL, NULL),
(5,  DATEADD(DAY,  -30, @ahora), N'fiado',   3,    2, 270.00, 0, NULL, NULL),
(6,  DATEADD(DAY,  -18, @ahora), N'fiado',   3,    2, 380.00, 0, NULL, NULL),
(7,  DATEADD(DAY,  -12, @ahora), N'fiado',   4,    2, 850.00, 0, NULL, NULL),
(8,  DATEADD(DAY,   -2, @ahora), N'fiado',   4,    2, 390.00, 1, 1,    N'Excepción autorizada por el dueño: cliente de confianza'),
(9,  DATEADD(DAY,  -22, @ahora), N'fiado',   5,    2, 225.00, 0, NULL, NULL),
(10, DATEADD(DAY,   -4, @ahora), N'fiado',   6,    2, 405.00, 0, NULL, NULL),
(11, DATEADD(DAY,  -70, @ahora), N'fiado',   7,    1, 411.00, 0, NULL, NULL),
(12, DATEADD(DAY,  -60, @ahora), N'fiado',   7,    1, 380.00, 0, NULL, NULL),
(13, DATEADD(DAY,  -14, @ahora), N'fiado',   9,    2, 410.00, 0, NULL, NULL),
(14, DATEADD(DAY,   -6, @ahora), N'fiado',   10,   2, 305.00, 0, NULL, NULL),
(15, DATEADD(HOUR,  -1, @ahora), N'contado', NULL, 2, 370.00, 0, NULL, NULL),
(16, DATEADD(DAY,   -1, @ahora), N'contado', NULL, 2, 140.00, 0, NULL, NULL),
(17, DATEADD(HOUR,  -3, @ahora), N'contado', NULL, 1, 177.00, 0, NULL, NULL);
SET IDENTITY_INSERT ventas OFF;

INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario, subtotal) VALUES
-- venta 1 (480)
(1, 1, 2,  40.00,  80.00), (1, 3, 1, 250.00, 250.00), (1, 7, 1, 150.00, 150.00),
-- venta 2 (164)
(2, 9, 1,  90.00,  90.00), (2, 8, 6,   9.00,  54.00), (2, 12, 4,  5.00,  20.00),
-- venta 3 (500)
(3, 16, 2, 175.00, 350.00), (3, 7, 1, 150.00, 150.00),
-- venta 4 (520)
(4, 1, 3,  40.00, 120.00), (4, 2, 2,  75.00, 150.00), (4, 3, 1, 250.00, 250.00),
-- venta 5 (270)
(5, 21, 1,  90.00,  90.00), (5, 22, 1, 110.00, 110.00), (5, 20, 2, 35.00, 70.00),
-- venta 6 (380)
(6, 9, 2,  90.00, 180.00), (6, 10, 1, 200.00, 200.00),
-- venta 7 (850)
(7, 16, 4, 175.00, 700.00), (7, 7, 1, 150.00, 150.00),
-- venta 8 (390) - la que pasó el límite
(8, 14, 2,  95.00, 190.00), (8, 10, 1, 200.00, 200.00),
-- venta 9 (225)
(9, 23, 1, 100.00, 100.00), (9, 24, 1,  85.00,  85.00), (9, 25, 1, 40.00, 40.00),
-- venta 10 (405)
(10, 6, 3,  45.00, 135.00), (10, 27, 2, 35.00,  70.00), (10, 10, 1, 200.00, 200.00),
-- venta 11 (411)
(11, 1, 5,  40.00, 200.00), (11, 4, 2,  38.00,  76.00), (11, 18, 1, 135.00, 135.00),
-- venta 12 (380)
(12, 26, 2, 65.00, 130.00), (12, 3, 1, 250.00, 250.00),
-- venta 13 (410)
(13, 29, 10, 20.00, 200.00), (13, 30, 2, 30.00, 60.00), (13, 7, 1, 150.00, 150.00),
-- venta 14 (305)
(14, 19, 2, 45.00,  90.00), (14, 13, 1, 25.00,  25.00), (14, 14, 2, 95.00, 190.00),
-- venta 15 (370) contado
(15, 16, 2, 175.00, 350.00), (15, 15, 1, 20.00, 20.00),
-- venta 16 (140) contado
(16, 12, 10, 5.00,  50.00), (16, 9, 1,  90.00,  90.00),
-- venta 17 (177) contado
(17, 8, 3,   9.00,  27.00), (17, 7, 1, 150.00, 150.00);

-- ---------------- Abonos ----------------
INSERT INTO abonos (id_cliente, id_usuario, fecha, monto, nota) VALUES
(1,  2, DATEADD(DAY, -15, @ahora), 300.00, NULL),
(1,  2, DATEADD(DAY,  -3, @ahora), 200.00, NULL),
(2,  1, DATEADD(DAY, -25, @ahora), 400.00, N'Abono parcial'),
(4,  2, DATEADD(DAY,  -5, @ahora), 100.00, NULL),
(5,  2, DATEADD(DAY, -10, @ahora), 225.00, N'Saldó la cuenta'),
(7,  1, DATEADD(DAY, -50, @ahora), 300.00, NULL),
(9,  2, DATEADD(DAY, -10, @ahora), 150.00, NULL),
(10, 2, DATEADD(DAY,  -2, @ahora), 100.00, NULL);

-- ---------------- Proveedores, compras y pagos (pocos, para el módulo de Miguel) ----------------
SET IDENTITY_INSERT proveedores ON;
INSERT INTO proveedores (id_proveedor, nombre, contacto, telefono) VALUES
(1, N'Distribuidora La Económica',    N'Héctor Reyes',   N'809-555-0201'),
(2, N'Cervecería y Bebidas del Este', N'Lourdes Díaz',   N'809-555-0202'),
(3, N'Lácteos del Cibao',             N'Manuel Tavárez', N'829-555-0203');
SET IDENTITY_INSERT proveedores OFF;

SET IDENTITY_INSERT compras ON;
INSERT INTO compras (id_compra, id_proveedor, id_usuario, fecha, total, estado_pago, fecha_vencimiento) VALUES
(1, 1, 1, DATEADD(DAY, -10, @ahora), 5600.00, N'parcial',   CAST(DATEADD(DAY,  5, @ahora) AS DATE)),
(2, 2, 1, DATEADD(DAY,  -3, @ahora), 6720.00, N'pendiente', CAST(DATEADD(DAY, 12, @ahora) AS DATE));
SET IDENTITY_INSERT compras OFF;

INSERT INTO detalle_compra (id_compra, id_producto, cantidad, costo_unitario, subtotal) VALUES
(1, 1, 100, 32.00, 3200.00), (1, 4, 80, 30.00, 2400.00),
(2, 16, 48, 140.00, 6720.00);

INSERT INTO pagos_proveedor (id_compra, id_usuario, fecha, monto, nota) VALUES
(1, 1, DATEADD(DAY, -10, @ahora), 3000.00, N'Pago inicial al recibir mercancía');

-- ---------------- Gastos ----------------
INSERT INTO gastos (id_usuario, fecha, descripcion, tipo, monto) VALUES
(1, DATEADD(DAY, -2, @ahora), N'Pago de luz (Edeeste)',   N'negocio', 1850.00),
(1, DATEADD(DAY, -1, @ahora), N'Transporte de mercancía', N'negocio',  300.00),
(1, DATEADD(DAY, -1, @ahora), N'Compra para la casa',     N'casa',     500.00);
