# Reglas de crédito y abonos

Diseño original de Eddian Hernández. La lógica se implementa en el [servicio de crédito](../backend/servicios/servicio_fiado.py).

| Regla | Aplicación |
| --- | --- |
| R1 · Saldo | Se calcula al restar los abonos de las ventas a crédito. |
| R2 · Límite inicial | El cliente nuevo recibe el límite configurado para el negocio. |
| R3 · Límite de la venta | El saldo más el importe de la venta puede alcanzar el límite. Superarlo requiere autorización. |
| R4 · Excepciones | Solo el propietario autoriza una excepción. Se registra quién autorizó el exceso. |
| R5 · Abonos | Un pago parcial o total se aplica al saldo general. Debe ser mayor que cero y puede cubrir hasta el saldo pendiente. |
| R6 · Atrasos | Se evalúa un saldo positivo y la antigüedad según el último abono o el primer crédito pendiente. El número de días viene de la configuración. |
| R7 · Permisos | Caja registra ventas dentro del límite y recibe abonos. El propietario cambia límites y autoriza excepciones. |
| R8 · Parámetros | Los valores configurables viven en la tabla `configuracion`. |

La venta a crédito registra el precio del catálogo y descuenta existencias en la misma transacción. El cajero puede consultar las cuentas atrasadas para dar seguimiento. El recordatorio puede copiarse para enviarlo en otro servicio.

La [API de crédito](api_fiado.md) documenta las operaciones y la [guía de flujos](casos_de_uso_fiado.md) muestra su uso desde la aplicación.
