# Arquitectura y datos de Mi Colmado

El navegador carga las pantallas de `public/` y llama a `/api` en el mismo dominio. FastAPI autoriza las operaciones con una cookie de sesión. SQLAlchemy y psycopg se conectan al esquema privado `colmado` en PostgreSQL. Vercel ejecuta la aplicación y Supabase aloja las bases de datos.

El diseño original de datos fue responsabilidad de Eddian Hernández. El esquema ejecutable se define en las [migraciones de PostgreSQL](../supabase/migrations).

## Relaciones principales

~~~mermaid
erDiagram
    ROLES ||--o{ USUARIOS : define
    USUARIOS ||--o{ VENTAS : registra
    CLIENTES o|--o{ VENTAS : "realiza a crédito"
    CLIENTES ||--o{ ABONOS : paga
    VENTAS ||--|{ DETALLE_VENTA : contiene
    PRODUCTOS ||--o{ DETALLE_VENTA : "se vende"
    CATEGORIAS ||--o{ PRODUCTOS : agrupa
    PROVEEDORES ||--o{ COMPRAS : suministra
    COMPRAS ||--|{ DETALLE_COMPRA : contiene
    COMPRAS ||--o{ PAGOS_PROVEEDOR : recibe
    PRODUCTOS ||--o{ DETALLE_COMPRA : "se compra"
~~~

El diario financiero de la V3 usa cuentas y partidas para operaciones manuales. Las ventas y compras conservan su historial operativo.

## Tablas de la versión principal

| Área | Tablas | Responsabilidad |
| --- | --- | --- |
| Configuración y acceso | `configuracion`, `roles`, `usuarios`, `sesiones`, `intentos_login` | Parámetros, usuarios, sesiones y control de intentos de acceso. |
| Catálogo | `categorias`, `productos` | Clasificación, precios y existencias. |
| Ventas y crédito | `clientes`, `ventas`, `detalle_venta`, `abonos` | Ventas, precios registrados, límites y pagos de clientes. |
| Compras | `proveedores`, `compras`, `detalle_compra`, `pagos_proveedor` | Recepciones, vencimientos y pagos aplicados. |
| Caja | `gastos`, `cierres_diarios` | Gastos, retiros y arqueo diario. |

La vista `vista_saldos_clientes` calcula el saldo de cada cliente con sus ventas a crédito y sus abonos.

## Tablas que agrega la V3

| Área | Tablas | Responsabilidad |
| --- | --- | --- |
| Negocio | `negocios` | Identidad, moneda y zona horaria del negocio. |
| Catálogo y códigos | `unidades_medida`, `presentaciones_producto`, `codigos_barras`, `historial_etiquetas` | Conversiones, presentaciones, escaneo y registro de etiquetas. |
| Operación | `movimientos_inventario`, `mediciones_peso`, `solicitudes_idempotentes` | Kardex, pesos con tara y control de solicitudes repetidas. |
| Finanzas | `cuentas_contables`, `asientos_contables`, `detalle_asiento` | Cuentas, apertura, movimientos y reversiones mediante débitos y créditos. |

La V3 tiene 28 tablas y una vista. Las cantidades y los costos unitarios fraccionarios usan hasta seis decimales. Los importes monetarios se guardan en pesos dominicanos con dos decimales.

## Reglas de registro

- Una venta conserva el precio y el costo del producto correspondiente a la operación. La existencia se ajusta dentro de la misma transacción.
- Los abonos reducen el saldo general del cliente. Las excepciones al límite conservan la identidad del propietario que las autorizó.
- Un pago a proveedor reduce el saldo de la compra que se seleccionó.
- El cierre compara el efectivo esperado con el efectivo contado. La fecha de negocio se calcula en `America/Santo_Domingo`.
- En la V3, PostgreSQL comprueba que los débitos y créditos de cada asiento sumen lo mismo. Una reversión conserva el original y añade sus partidas inversas.
- Los nombres históricos de campos y rutas se conservan donde la API o la base los requieren.

[Estado y validación de la V3](https://github.com/20242505/colmado-fiado-v2/blob/feature/erp-financiero-v3/docs/erp-v3/STATUS.md) · [Guía de instalación](guia_equipo.md)
