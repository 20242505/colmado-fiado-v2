# Diagrama de casos de uso — Módulo de fiado

Actor: **Encargado de caja**, quien atiende el mostrador y lleva las cuentas de los clientes.

```mermaid
flowchart LR
  E([Encargado de caja])
  subgraph S[Sistema de fiado]
    direction TB
    U1([Consultar lista de clientes])
    U2([Registrar cliente nuevo])
    U3([Editar datos del cliente])
    U4([Definir límite de crédito])
    U5([Consultar estado de cuenta])
    U6([Fiar una venta])
    U7([Registrar un abono])
    V1([Verificar límite de crédito])
    V2([Identificar cliente en atraso])
  end
  E --- U1 & U2 & U3 & U4 & U5 & U6 & U7
  U6 -. include .-> V1
  U5 -. include .-> V2
```

| Caso de uso | Pantalla | Endpoint |
|---|---|---|
| Consultar lista de clientes | `clientes.html` | `GET /api/clientes` |
| Registrar cliente nuevo | `clientes.html` | `POST /api/clientes` |
| Editar datos del cliente | `clientes.html` | `PUT /api/clientes/{id}` |
| Definir límite de crédito | `clientes.html` | `PUT /api/clientes/{id}/limite` |
| Consultar estado de cuenta | `estado_cuenta.html` | `GET /api/clientes/{id}/estado-cuenta` |
| Fiar una venta | `venta_caja.html` | `POST /api/fiado/ventas` |
| Registrar un abono | `venta_caja.html` | `POST /api/fiado/abonos` |

## Descripción breve

- **Fiar una venta:** el encargado elige al cliente, indica el monto y una descripción opcional. La venta se suma al saldo pendiente si el cliente tiene crédito disponible.
- **Registrar un abono:** el encargado elige al cliente e indica el monto pagado. El abono se resta del saldo pendiente.
- **Consultar estado de cuenta:** muestra saldo, crédito disponible, movimientos y si el cliente está en atraso.
