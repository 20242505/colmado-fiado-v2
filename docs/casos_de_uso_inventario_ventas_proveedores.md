# Flujos de punto de venta, inventario y compras

| Caso | Perfil | Resultado |
| --- | --- | --- |
| CU-I01 Registrar venta de contado | Caja o Propietario | Guarda la venta y reduce las existencias. |
| CU-I02 Gestionar el catálogo | Inventario o Propietario | Registra productos, precios, categorías y existencias. |
| CU-I03 Consultar reposición | Inventario o Propietario | Identifica los productos que alcanzaron su mínimo. |
| CU-I04 Registrar compra | Propietario | Actualiza el inventario y conserva el vencimiento de la compra. |
| CU-I05 Pagar compra | Propietario | Aplica el importe a una compra y actualiza su saldo pendiente. |

## Venta e inventario

Caja selecciona productos, cantidades y forma de venta. El servidor toma los precios del catálogo y confirma las existencias antes de registrar la venta. La existencia y los detalles de venta cambian dentro de la misma transacción.

El propietario o el perfil de Inventario puede ajustar existencias y consultar alertas. En la V3, el catálogo admite códigos de barras, unidades y presentaciones, etiquetas, kardex e importación por archivo. El punto de venta puede buscar o escanear un artículo y pedir el peso neto cuando corresponde.

## Compras y pagos

El propietario selecciona un proveedor, registra la mercancía recibida y revisa el vencimiento. La compra aumenta existencias y queda pendiente hasta que se aplican sus pagos. La V3 acepta compras por presentación y conversiones entre unidades compatibles.

[Flujos de Mi Colmado](diagrama_casos_de_uso.md) · [Crédito y cuentas por cobrar](api_fiado.md)
