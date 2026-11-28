# Modelo de datos — Sistema para colmados

Responsable: Eddian Hernández.
Fuente de verdad: [`db/schema.sql`](../db/schema.sql). Base de datos: SQL Server (Azure SQL en la nube), una sola compartida por todos los servicios. Fechas con hora guardadas en UTC.

## 1. Diagrama entidad-relación

```mermaid
erDiagram
    roles ||--o{ usuarios : "tiene"
    usuarios ||--o{ ventas : "registra"
    usuarios ||--o{ ventas : "autoriza excepción"
    usuarios ||--o{ abonos : "recibe"
    usuarios ||--o{ compras : "registra"
    usuarios ||--o{ pagos_proveedor : "registra"
    usuarios ||--o{ gastos : "registra"
    usuarios ||--o{ cierres_diarios : "realiza"

    clientes ||--o{ ventas : "compra (fiado)"
    clientes ||--o{ abonos : "paga"

    categorias ||--o{ productos : "agrupa"
    productos ||--o{ detalle_venta : "se vende en"
    productos ||--o{ detalle_compra : "se compra en"

    ventas ||--|{ detalle_venta : "contiene"

    proveedores ||--o{ compras : "vende al colmado"
    compras ||--|{ detalle_compra : "contiene"
    compras ||--o{ pagos_proveedor : "se paga con"

    configuracion {
        nvarchar clave PK
        nvarchar valor
        nvarchar descripcion
        datetime2 fecha_actualizacion
    }
    roles {
        int id_rol PK
        nvarchar nombre UK
        nvarchar descripcion
    }
    usuarios {
        int id_usuario PK
        nvarchar nombre
        nvarchar nombre_usuario UK
        nvarchar clave_hash
        int id_rol FK
        bit activo
        datetime2 fecha_creacion
    }
    clientes {
        int id_cliente PK
        nvarchar nombre
        nvarchar cedula UK
        nvarchar telefono
        nvarchar direccion
        decimal limite_credito
        bit activo
        datetime2 fecha_registro
    }
    categorias {
        int id_categoria PK
        nvarchar nombre UK
    }
    productos {
        int id_producto PK
        nvarchar codigo UK
        nvarchar nombre
        int id_categoria FK
        decimal precio_compra
        decimal precio_venta
        int existencia
        int existencia_minima
        bit activo
    }
    ventas {
        int id_venta PK
        datetime2 fecha
        nvarchar tipo "contado | fiado"
        int id_cliente FK
        int id_usuario FK
        decimal total
        bit excede_limite
        int autorizada_por FK
        nvarchar nota
    }
    detalle_venta {
        int id_detalle_venta PK
        int id_venta FK
        int id_producto FK
        int cantidad
        decimal precio_unitario
        decimal subtotal
    }
    abonos {
        int id_abono PK
        int id_cliente FK
        int id_usuario FK
        datetime2 fecha
        decimal monto
        nvarchar nota
    }
    proveedores {
        int id_proveedor PK
        nvarchar nombre
        nvarchar contacto
        nvarchar telefono
        bit activo
    }
    compras {
        int id_compra PK
        int id_proveedor FK
        int id_usuario FK
        datetime2 fecha
        decimal total
        nvarchar estado_pago "pendiente | parcial | pagada"
        date fecha_vencimiento
    }
    detalle_compra {
        int id_detalle_compra PK
        int id_compra FK
        int id_producto FK
        int cantidad
        decimal costo_unitario
        decimal subtotal
    }
    pagos_proveedor {
        int id_pago_proveedor PK
        int id_compra FK
        int id_usuario FK
        datetime2 fecha
        decimal monto
        nvarchar nota
    }
    gastos {
        int id_gasto PK
        int id_usuario FK
        datetime2 fecha
        nvarchar descripcion
        nvarchar tipo "negocio | casa"
        decimal monto
    }
    cierres_diarios {
        int id_cierre PK
        date fecha UK
        int id_usuario FK
        decimal total_ventas_contado
        decimal total_ventas_fiado
        decimal total_abonos
        decimal total_gastos
        decimal costo_mercancia
        decimal ganancia
        decimal efectivo_esperado
        decimal efectivo_contado
        decimal diferencia
        nvarchar observaciones
        datetime2 fecha_registro
    }
```

## 2. Decisiones de diseño (para defender en clase)

1. **El saldo del cliente no se guarda, se calcula.** Saldo = suma de ventas a fiado − suma de abonos. Si se guardara en una columna, podría quedar desactualizado si alguien olvida sumarle o restarle. La vista `vista_saldos_clientes` hace ese cálculo para quien lo necesite (cierre, reportes).
2. **Una sola tabla de ventas** con la columna `tipo` (`contado` o `fiado`). Así el cierre diario suma ventas sin consultar dos tablas, y una venta a fiado tiene el mismo detalle que una de contado.
3. **Los abonos van al saldo general**, no a una venta específica. Es como trabaja la libreta del colmado y es más simple.
4. **Excepción al límite con responsable.** `excede_limite` + `autorizada_por` guardan que la venta pasó el límite y qué usuario (el dueño) la autorizó. Una restricción `CHECK` impide marcar la excepción sin autorizador.
5. **Configuración en tabla, no en código.** `configuracion` es clave/valor: `limite_credito_inicial` y `dias_para_atraso`. El dueño los cambia sin recompilar.
6. **Precio guardado en el detalle.** `detalle_venta.precio_unitario` guarda el precio del momento; si mañana sube el arroz, las ventas viejas no cambian.
7. **Gastos separados en `negocio` y `casa`**, para mostrar en el cierre cuánto dinero se fue a la familia (problema 3).
8. **Montos en `DECIMAL(12,2)`**: exactos (sin errores de redondeo de los decimales flotantes), hasta RD$9,999,999,999.99. **Textos en `NVARCHAR`** para guardar tildes y ñ.
9. **Índices** en las columnas por las que más se busca o se une: nombres de clientes y productos, fechas de ventas/abonos/gastos, llaves foráneas.
10. **Fechas en UTC** (`DATETIME2` con `SYSUTCDATETIME()`): todos los servicios guardan la misma hora de referencia; el front la convierte a hora de República Dominicana.

## 3. Diccionario de datos

Abreviaturas: PK = llave primaria, FK = llave foránea, UK = valor único, NN = no nulo.

### configuracion
| Campo | Tipo | Descripción |
|---|---|---|
| clave | NVARCHAR(50) PK | Nombre del parámetro (`limite_credito_inicial`, `dias_para_atraso`). |
| valor | NVARCHAR(200) NN | Valor del parámetro como texto; cada servicio lo convierte a número. |
| descripcion | NVARCHAR(250) | Para qué sirve el parámetro. |
| fecha_actualizacion | DATETIME2 NN | Última vez que se cambió. Por defecto `SYSUTCDATETIME()` (hora UTC). |

### roles
| Campo | Tipo | Descripción |
|---|---|---|
| id_rol | INT PK | Identificador autoincremental. |
| nombre | NVARCHAR(30) NN UK | `dueno` o `empleado`. |
| descripcion | NVARCHAR(200) | Qué puede hacer el rol. |

### usuarios
| Campo | Tipo | Descripción |
|---|---|---|
| id_usuario | INT PK | Identificador autoincremental. |
| nombre | NVARCHAR(100) NN | Nombre completo. |
| nombre_usuario | NVARCHAR(50) NN UK | Usuario para iniciar sesión. |
| clave_hash | NVARCHAR(255) NN | Clave cifrada (el módulo de login define el algoritmo). |
| id_rol | INT NN FK → roles | Rol del usuario. |
| activo | BIT NN | Si puede usar el sistema. Por defecto 1 (sí). |
| fecha_creacion | DATETIME2 NN | Cuándo se creó. |

### clientes
| Campo | Tipo | Descripción |
|---|---|---|
| id_cliente | INT PK | Identificador autoincremental. |
| nombre | NVARCHAR(100) NN | Nombre del cliente. Con índice (la búsqueda no distingue mayúsculas). |
| cedula | NVARCHAR(13) UK | Cédula (opcional). No se repite: índice único filtrado `WHERE cedula IS NOT NULL`, porque en SQL Server un UNIQUE normal solo admite un NULL. |
| telefono | NVARCHAR(20) | Teléfono para recordatorios. Con índice. |
| direccion | NVARCHAR(200) | Dirección de referencia. |
| limite_credito | DECIMAL(12,2) NN | Máximo de saldo permitido. ≥ 0. Al registrar toma `limite_credito_inicial`. |
| activo | BIT NN | Cliente inactivo no puede recibir fiado nuevo. |
| fecha_registro | DATETIME2 NN | Cuándo se registró. |

### categorias
| Campo | Tipo | Descripción |
|---|---|---|
| id_categoria | INT PK | Identificador autoincremental. |
| nombre | NVARCHAR(60) NN UK | Nombre de la categoría (Bebidas, Abarrotes...). |

### productos
| Campo | Tipo | Descripción |
|---|---|---|
| id_producto | INT PK | Identificador autoincremental. |
| codigo | NVARCHAR(30) NN UK | Código interno o de barras. |
| nombre | NVARCHAR(100) NN | Nombre del producto. Con índice. |
| id_categoria | INT NN FK → categorias | Categoría. |
| precio_compra | DECIMAL(12,2) NN | Costo al proveedor. ≥ 0. Sirve para calcular ganancia. |
| precio_venta | DECIMAL(12,2) NN | Precio al público. ≥ 0. |
| existencia | INT NN | Unidades disponibles. ≥ 0. |
| existencia_minima | INT NN | Punto de reposición: si existencia ≤ este valor, hay alerta. |
| activo | BIT NN | Si se sigue vendiendo. |

### ventas
| Campo | Tipo | Descripción |
|---|---|---|
| id_venta | INT PK | Identificador autoincremental. |
| fecha | DATETIME2 NN | Fecha y hora de la venta. Con índice. |
| tipo | NVARCHAR(10) NN | `contado` o `fiado`. Con índice. |
| id_cliente | INT FK → clientes | Obligatorio si `tipo = 'fiado'`. Con índice. |
| id_usuario | INT NN FK → usuarios | Quién registró la venta. |
| total | DECIMAL(12,2) NN | Suma de los subtotales del detalle. |
| excede_limite | BIT NN | 1 si la venta dejó al cliente por encima de su límite. |
| autorizada_por | INT FK → usuarios | Dueño que autorizó la excepción. Obligatorio si `excede_limite`. |
| nota | NVARCHAR(250) | Observación libre. |

### detalle_venta
| Campo | Tipo | Descripción |
|---|---|---|
| id_detalle_venta | INT PK | Identificador autoincremental. |
| id_venta | INT NN FK → ventas | Venta a la que pertenece (se borra con la venta). |
| id_producto | INT NN FK → productos | Producto vendido. |
| cantidad | INT NN | Unidades. > 0. |
| precio_unitario | DECIMAL(12,2) NN | Precio en el momento de la venta. |
| subtotal | DECIMAL(12,2) NN | cantidad × precio_unitario. |

### abonos
| Campo | Tipo | Descripción |
|---|---|---|
| id_abono | INT PK | Identificador autoincremental. |
| id_cliente | INT NN FK → clientes | Cliente que paga. Con índice. |
| id_usuario | INT NN FK → usuarios | Quién recibió el dinero. |
| fecha | DATETIME2 NN | Fecha del abono. Con índice. |
| monto | DECIMAL(12,2) NN | Monto pagado. > 0 y no mayor que el saldo. |
| nota | NVARCHAR(250) | Observación libre. |

### proveedores
| Campo | Tipo | Descripción |
|---|---|---|
| id_proveedor | INT PK | Identificador autoincremental. |
| nombre | NVARCHAR(100) NN | Nombre de la empresa o persona. |
| contacto | NVARCHAR(100) | Vendedor o persona de contacto. |
| telefono | NVARCHAR(20) | Teléfono. |
| activo | BIT NN | Si se le sigue comprando. |

### compras
| Campo | Tipo | Descripción |
|---|---|---|
| id_compra | INT PK | Identificador autoincremental. |
| id_proveedor | INT NN FK → proveedores | A quién se compró. |
| id_usuario | INT NN FK → usuarios | Quién registró la compra. |
| fecha | DATETIME2 NN | Fecha de la compra. |
| total | DECIMAL(12,2) NN | Total de la factura del proveedor. |
| estado_pago | NVARCHAR(10) NN | `pendiente`, `parcial` o `pagada`. Con índice. |
| fecha_vencimiento | DATE | Fecha límite para pagar (para recordatorios). Con índice. |

### detalle_compra
| Campo | Tipo | Descripción |
|---|---|---|
| id_detalle_compra | INT PK | Identificador autoincremental. |
| id_compra | INT NN FK → compras | Compra a la que pertenece (se borra con la compra). |
| id_producto | INT NN FK → productos | Producto comprado. |
| cantidad | INT NN | Unidades. > 0. |
| costo_unitario | DECIMAL(12,2) NN | Costo por unidad. |
| subtotal | DECIMAL(12,2) NN | cantidad × costo_unitario. |

### pagos_proveedor
| Campo | Tipo | Descripción |
|---|---|---|
| id_pago_proveedor | INT PK | Identificador autoincremental. |
| id_compra | INT NN FK → compras | Compra que se está pagando. |
| id_usuario | INT NN FK → usuarios | Quién registró el pago. |
| fecha | DATETIME2 NN | Fecha del pago. |
| monto | DECIMAL(12,2) NN | Monto pagado. > 0. |
| nota | NVARCHAR(250) | Observación libre. |

### gastos
| Campo | Tipo | Descripción |
|---|---|---|
| id_gasto | INT PK | Identificador autoincremental. |
| id_usuario | INT NN FK → usuarios | Quién registró el gasto. |
| fecha | DATETIME2 NN | Fecha del gasto. Con índice. |
| descripcion | NVARCHAR(200) NN | En qué se gastó. |
| tipo | NVARCHAR(10) NN | `negocio` o `casa`. |
| monto | DECIMAL(12,2) NN | Monto. > 0. |

### cierres_diarios
| Campo | Tipo | Descripción |
|---|---|---|
| id_cierre | INT PK | Identificador autoincremental. |
| fecha | DATE NN UK | Día que se cierra (uno por día). |
| id_usuario | INT NN FK → usuarios | Quién hizo el cierre. |
| total_ventas_contado | DECIMAL(12,2) NN | Ventas de contado del día. |
| total_ventas_fiado | DECIMAL(12,2) NN | Ventas a fiado del día (no entraron en efectivo). |
| total_abonos | DECIMAL(12,2) NN | Abonos de fiado recibidos en el día. |
| total_gastos | DECIMAL(12,2) NN | Gastos del día. |
| costo_mercancia | DECIMAL(12,2) NN | Costo (precio_compra) de lo vendido. |
| ganancia | DECIMAL(12,2) NN | Ventas − costo de mercancía − gastos de negocio. Lo calcula el módulo de cierre. |
| efectivo_esperado | DECIMAL(12,2) NN | Lo que debería haber en caja. |
| efectivo_contado | DECIMAL(12,2) | Lo que se contó físicamente. |
| diferencia | DECIMAL(12,2) | efectivo_contado − efectivo_esperado. |
| observaciones | NVARCHAR(250) | Notas del cierre. |
| fecha_registro | DATETIME2 NN | Cuándo se guardó el cierre. |

### vista_saldos_clientes (vista)
| Campo | Tipo | Descripción |
|---|---|---|
| id_cliente, nombre, limite_credito | — | Datos del cliente. |
| total_fiado | DECIMAL | Suma de sus ventas a fiado. |
| total_abonado | DECIMAL | Suma de sus abonos. |
| saldo | DECIMAL | total_fiado − total_abonado. |
| primer_fiado | DATETIME2 | Fecha de su primera venta a fiado. |
| ultimo_abono | DATETIME2 | Fecha de su último abono. |
