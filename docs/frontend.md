# Pantallas del colmado

Responsables: Ian Lara y Pedro Eusebio (front end). El frontend usa HTML, CSS y JavaScript sin frameworks y se sirve junto con la API de FastAPI.

## Guía por pantalla

**Ian Lara**
- `clientes.html` + `css/clientes.css` — lista de clientes, registrar cliente nuevo, editar, definir límite de crédito. Consume `GET/POST /api/clientes`, `PUT /api/clientes/{id}`, `PUT /api/clientes/{id}/limite` de la API (ver [docs/api_fiado.md](api_fiado.md)).
- `estado_cuenta.html` + `css/estado_cuenta.css` — estado de cuenta de un cliente (saldo, movimientos, si está en atraso). Consume `GET /api/clientes/{id}/estado-cuenta`.
- `venta_caja.html` + `css/venta_caja.css` — pantalla de caja: fiar una venta (`POST /api/fiado/ventas`) y registrar un abono (`POST /api/fiado/abonos`).
- Doc a entregar: `docs/diagrama_casos_de_uso.md`.

**Pedro Eusebio**
- `inventario.html` + `css/inventario.css` — catálogo de productos, categorías, existencias y alertas.
- `cierre_diario.html` + `css/cierre_diario.css` — resumen de ventas, fiado y gastos, y cuadre de efectivo.
- `login.html` + `css/login.css` — inicio de sesión.
- `usuarios.html` + `css/usuarios.css` — gestión de usuarios y permisos.
