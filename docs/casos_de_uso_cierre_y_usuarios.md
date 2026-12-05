# Flujos de caja, gastos y equipo

| Caso | Perfil | Ruta |
| --- | --- | --- |
| CU-U01 Iniciar sesión | Propietario, Caja o Inventario | `POST /api/auth/login` |
| CU-U02 Gestionar equipo | Propietario | `GET /api/usuarios`, `POST /api/usuarios` y `PUT /api/usuarios/{id}` |
| CU-C01 Registrar gasto | Propietario | `POST /api/gastos` |
| CU-C02 Realizar cierre diario | Propietario | `GET /api/cierres/resumen` y `POST /api/cierres` |

## Iniciar sesión y gestionar perfiles

Cada integrante usa su cuenta. El navegador recibe una cookie de sesión y abre el panel, el punto de venta o el inventario según el perfil. El propietario crea, edita y desactiva cuentas desde **Equipo y accesos**. La aplicación requiere que quede un propietario activo.

## Gastos y cierre diario

El propietario clasifica la salida como gasto del negocio o retiro personal. El retiro reduce el efectivo de caja y queda separado del cálculo de ganancia.

Al cierre, se revisan las ventas de contado y a crédito, los abonos y los gastos del día. El efectivo esperado considera las entradas de caja y las salidas registradas. El propietario digita el efectivo contado y confirma la diferencia. Las ventas, abonos y gastos de esa jornada quedan cerrados a nuevas escrituras.

## Finanzas de la V3

El propietario puede abrir un diario contable documentado, registrar transferencias y consultar saldos a una fecha. Los movimientos se pueden revertir mediante un asiento inverso. El diario recibe registros manuales en la versión de pruebas.

[Flujos de Mi Colmado](diagrama_casos_de_uso.md) · [Arquitectura y datos](modelo_datos.md)
