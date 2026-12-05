# Flujos de Mi Colmado

Mi Colmado organiza la operación de un pequeño comercio en torno a tres perfiles. La API controla qué puede consultar o modificar cada perfil.

~~~mermaid
flowchart LR
    caja["Caja"] --> venta["Ventas de contado y a crédito"]
    caja --> clientes["Clientes, saldos y abonos"]
    inventario["Inventario"] --> catalogo["Catálogo, existencias y reposición"]
    propietario["Propietario"] --> gestion["Resumen del negocio y equipo"]
    propietario --> compras["Compras y pagos a proveedores"]
    propietario --> cierre["Gastos y cierre de caja"]
    propietario --> finanzas["Diario financiero de la V3"]
    venta --> catalogo
    venta --> cierre
    compras --> catalogo
~~~

El propietario también puede realizar las operaciones de Caja e Inventario. El diario financiero de la V3 se alimenta de movimientos manuales.

| Flujo | Pantalla | Operaciones principales |
| --- | --- | --- |
| Caja | `venta_caja.html` | `POST /api/ventas/contado`, `POST /api/ventas/credito` y `POST /api/abonos` |
| Clientes | `clientes.html` y `estado_cuenta.html` | `GET /api/clientes` y `GET /api/clientes/{id}/estado-cuenta` |
| Inventario | `inventario.html` | Catálogo, categorías, reposición y ajustes |
| Compras | `proveedores.html` | Recepción de mercancía y pagos a proveedores |
| Administración | `panel.html`, `cierre_diario.html` y `usuarios.html` | Resumen del negocio, caja y gestión de accesos |
| Finanzas V3 | `finanzas.html` | Cuentas, apertura, movimientos y reversiones |

Consulta las [versiones desplegadas](../README.md#versiones-y-despliegue) y el [modelo de datos](modelo_datos.md).
