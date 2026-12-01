Responsables: Ian Lara y Pedro Eusebio (front end). HTML + CSS puro, sin frameworks, servido por Live Server en el puerto 5500. Llaman a las APIs con `fetch` sencillo (JSON), apuntando a `http://localhost:5001` (fiado, Eddian), `http://localhost:5002` (inventario/ventas/proveedores, Miguel) y `http://localhost:5003` (cierre/usuarios, por definir). CORS ya está abierto para `localhost:5500` en los tres servicios.

## Guía por pantalla

**Ian Lara**
- `clientes.html` + `css/clientes.css` — lista de clientes, registrar cliente nuevo, editar, definir límite de crédito. Consume `GET/POST /api/clientes`, `PUT /api/clientes/{id}`, `PUT /api/clientes/{id}/limite` de `Fiado.Api` (ver [docs/api_fiado.md](../docs/api_fiado.md)).
- `estado_cuenta.html` + `css/estado_cuenta.css` — estado de cuenta de un cliente (saldo, movimientos, si está en atraso). Consume `GET /api/clientes/{id}/estado-cuenta`.
- `venta_caja.html` + `css/venta_caja.css` — pantalla de caja: fiar una venta (`POST /api/fiado/ventas`) y registrar un abono (`POST /api/fiado/abonos`). Esta pantalla también necesitará ventas de contado cuando Miguel tenga su endpoint listo (puerto 5002).
- Doc a entregar: `docs/diagrama_casos_de_uso.md`.

**Pedro Eusebio**
- `inventario.html` + `css/inventario.css` — lista de productos/categorías y su stock. Consume el servicio de Miguel (puerto 5002) cuando esté listo.
- `cierre_diario.html` + `css/cierre_diario.css` — pantalla de cierre diario (ventas, fiado, gastos, efectivo esperado). Consume el servicio de cierre (puerto 5003, responsable por definir).
- `login.html` + `css/login.css` — inicio de sesión.
- `usuarios.html` + `css/usuarios.css` — gestión de usuarios y permisos.
- Ambas pantallas (login/usuarios) consumen el servicio de cierre/usuarios (puerto 5003), que todavía no tiene responsable asignado — mientras tanto se puede maquetar con datos de ejemplo fijos en el HTML.
- Doc a entregar: `docs/casos_de_uso_cierre_y_usuarios.md`.

## Reglas comunes
- Nada de frameworks (React, Vue, Bootstrap, etc.) — HTML y CSS planos, JavaScript simple si hace falta para el `fetch`.
- No editar el `.css` ni el `.html` de la pantalla del compañero.
- Si un endpoint que necesitas todavía no existe, avisa en el grupo al responsable de ese servicio en vez de inventar la respuesta.
- Antes de empezar: `git pull`. Antes de subir: `git pull --rebase` y `git push` (ver `docs/guia_equipo.md`, sección 6).
