# API de clientes y cuentas por cobrar

Las rutas usan una cookie de sesión. Caja y Propietario pueden gestionar clientes, registrar ventas a crédito y recibir abonos. El propietario controla los límites y consulta el total pendiente del negocio.

| Operación | Ruta | Datos principales |
| --- | --- | --- |
| Buscar clientes | `GET /api/clientes?buscar=ana` | Nombre, saldo y límite de crédito |
| Crear cliente | `POST /api/clientes` | Nombre y datos de contacto |
| Ver o editar un cliente | `GET /api/clientes/{id}` y `PUT /api/clientes/{id}` | Datos de identificación y contacto |
| Consultar estado de cuenta | `GET /api/clientes/{id}/estado-cuenta` | Ventas a crédito, abonos, saldo y movimientos |
| Consultar atrasos | `GET /api/clientes/atrasados` | Clientes con saldo atrasado y texto para recordatorio |
| Cambiar límite | `PUT /api/clientes/{id}/limite` | `nuevoLimite` y sesión de propietario |
| Registrar venta a crédito | `POST /api/ventas/credito` | `idCliente` y `productos` |
| Registrar abono | `POST /api/abonos` | `idCliente` y `monto` |
| Consultar deuda total | `GET /api/creditos/saldo-pendiente` | Sesión de propietario |

## Registrar una venta a crédito

~~~json
{
  "idCliente": 7,
  "productos": [{"idProducto": 18, "cantidad": 2}]
}
~~~

El servidor toma el precio del catálogo, comprueba stock y calcula el saldo resultante. Si se supera el límite, devuelve `409 LIMITE_EXCEDIDO`. El propietario puede autorizar la excepción desde su sesión. También puede autorizarla al cajero mediante el formulario de la aplicación. La identidad del autorizador se registra con la venta.

En la V3 los productos por peso incluyen una medición. La cotización valida peso, unidad y disponibilidad antes de confirmar la venta. Para repetir una escritura tras un error de conexión, la V3 admite la cabecera `Idempotency-Key`.

## Registrar un abono

~~~json
{"idCliente": 7, "monto": 150}
~~~

El abono se aplica al saldo general del cliente. La API verifica el importe y devuelve el saldo actualizado. Después del cierre del día se rechazan escrituras para esa jornada.

La documentación interactiva de cada despliegue describe los esquemas y las respuestas de esa versión. Los identificadores históricos de la API siguen disponibles por compatibilidad.

[API del sitio principal](https://colmado-fiado-v2.vercel.app/api/docs) · [API de la V3](https://colmado-fiado-v2-git-feature-erp-financiero-v3-20242505.vercel.app/api/docs) · [Reglas de crédito](reglas_fiado.md)
