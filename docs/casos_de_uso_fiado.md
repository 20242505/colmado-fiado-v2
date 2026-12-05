# Flujos de clientes y ventas a crédito

| Caso | Perfil | Resultado |
| --- | --- | --- |
| CU-F01 Registrar cliente | Caja o Propietario | Guarda su identificación y contacto con el límite de crédito inicial del negocio. |
| CU-F02 Registrar venta a crédito | Caja o Propietario | Guarda venta y detalle, descuenta existencias y aumenta el saldo del cliente. |
| CU-F03 Recibir abono | Caja o Propietario | Reduce el saldo y conserva fecha, importe y operador. |
| CU-F04 Consultar estado de cuenta | Caja o Propietario | Muestra ventas, abonos, saldo y movimientos del cliente. |
| CU-F05 Cambiar límite de crédito | Propietario | Actualiza el límite para futuras compras. |
| CU-F06 Consultar atrasos | Caja o Propietario | Muestra las cuentas atrasadas y un recordatorio que se puede copiar. |

## Venta a crédito

1. Abre **Punto de venta**, agrega los productos y selecciona venta a crédito.
2. Selecciona al cliente. Confirma productos, cantidades y total.
3. La API comprueba existencia, precio y límite. Al aceptar la venta, registra el costo del producto y descuenta el inventario dentro de la misma transacción.
4. Si se supera el límite, el propietario puede autorizar la excepción. La venta conserva quién autorizó y quién atendió la caja.

## Abono y estado de cuenta

Selecciona al cliente, revisa el saldo y registra el pago. El importe puede cubrir una parte o la totalidad de la deuda. La aplicación muestra el saldo actualizado y agrega el movimiento al estado de cuenta. La jornada cerrada queda disponible para consulta.

[API de cuentas por cobrar](api_fiado.md) · [Reglas de crédito](reglas_fiado.md)
