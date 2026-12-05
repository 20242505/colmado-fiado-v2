# Pantallas de Mi Colmado

La interfaz se sirve desde `public/`. El navegador y la API comparten el mismo dominio. FastAPI valida las sesiones y autoriza cada operación.

| Pantalla | Qué ofrece |
| --- | --- |
| Acceso | Inicio de sesión con la cuenta asignada al negocio |
| Resumen | Indicadores de ventas, inventario, crédito, caja y compras para el propietario |
| Punto de venta | Venta de contado o a crédito, selección de productos y registro de abonos |
| Historial | Consulta de ventas según el perfil activo |
| Clientes y cuentas por cobrar | Datos de clientes, límites, saldos, abonos y cuentas con atraso |
| Inventario | Catálogo, precios, existencias y alertas de reposición |
| Proveedores | Compras, vencimientos y pagos |
| Cierre de caja | Desglose diario, gastos, efectivo esperado y diferencia de caja |
| Usuarios | Alta, edición y desactivación de cuentas por el propietario |
| Finanzas V3 | Cuentas, saldos a una fecha, transferencias y reversiones |

En la V3, el punto de venta admite escaneo y captura manual del peso con tara. Inventario permite importar CSV/XLSX, consultar el kardex y descargar etiquetas de códigos de barras. Consulta la [vista previa y las versiones](../README.md#versiones-y-despliegue).
