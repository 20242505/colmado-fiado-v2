Responsables: Ian Lara y Pedro Eusebio (front end). El frontend usa HTML, CSS y JavaScript sin frameworks y se sirve con Live Server en el puerto 5500.

## Guía por pantalla

**Ian Lara**
- `clientes.html` + `css/clientes.css` — lista de clientes, registrar cliente nuevo, editar, definir límite de crédito. Consume `GET/POST /api/clientes`, `PUT /api/clientes/{id}`, `PUT /api/clientes/{id}/limite` de `Fiado.Api` (ver [docs/api_fiado.md](../docs/api_fiado.md)).
- `estado_cuenta.html` + `css/estado_cuenta.css` — estado de cuenta de un cliente (saldo, movimientos, si está en atraso). Consume `GET /api/clientes/{id}/estado-cuenta`.
- `venta_caja.html` + `css/venta_caja.css` — pantalla de caja: fiar una venta (`POST /api/fiado/ventas`) y registrar un abono (`POST /api/fiado/abonos`). Esta pantalla también necesitará ventas de contado cuando Miguel tenga su endpoint listo (puerto 5002).
- Doc a entregar: `docs/diagrama_casos_de_uso.md`.

**Pedro Eusebio**
- `inventario.html` + `css/inventario.css` — catálogo de productos, categorías, existencias y alertas.
- `cierre_diario.html` + `css/cierre_diario.css` — resumen de ventas, fiado y gastos, y cuadre de efectivo.
- `login.html` + `css/login.css` — inicio de sesión.
- `usuarios.html` + `css/usuarios.css` — gestión de usuarios y permisos.

### Probar las pantallas de Pedro

Abre `frontend/login.html` con Live Server. Puedes entrar directamente en modo demostración o usar el usuario `demo` y la contraseña `colmado-demo`. El menú enlaza a Inventario, Cierre diario y Usuarios. Caja y ventas, Clientes y fiado y Estados de cuenta aparecen como pendientes mientras se terminan sus pantallas.

Los datos son ficticios y los cambios de cada pantalla duran hasta recargarla. Las cuatro pantallas funcionan en el navegador sin llamar a las APIs. La integración se coordinará cuando el equipo de backend confirme que sus APIs están listas.

Cada página conserva su estructura y sus plantillas de filas en el HTML, sus estilos en `css/<pantalla>.css` y su comportamiento en `js/<pantalla>.js`. Las páginas del panel reutilizan `css/base.css` y `js/app.js`.

## Reglas comunes
- Nada de frameworks (React, Vue, Bootstrap, etc.) — HTML y CSS planos, JavaScript simple si hace falta para el `fetch`.
- No editar el `.css` ni el `.html` de la pantalla del compañero.
- Si un endpoint que necesitas todavía no existe, avisa en el grupo al responsable de ese servicio en vez de inventar la respuesta.
- Antes de empezar: `git pull`. Antes de subir: `git pull --rebase` y `git push` (ver `docs/guia_equipo.md`, sección 6).
