# API del servicio de fiado y clientes

Responsable: Eddian Hernández. Código: [`servicios/fiado/`](../servicios/fiado/).

- **URL base:** `http://localhost:5001`
- **Swagger (probar los endpoints desde el navegador):** `http://localhost:5001/swagger`
- **Formato:** JSON, nombres en camelCase (`idCliente`, `limiteCredito`).
- **CORS:** habilitado para el front servido con Live Server: `http://localhost:5500` y `http://127.0.0.1:5500`.
- **Base de datos:** el servicio lee la conexión de la variable `DATABASE_URL` (ver [guia_equipo.md](guia_equipo.md)).
- **Fechas:** ISO 8601 en UTC (`2026-11-27T14:30:00Z`). El front las convierte a hora local.
- **Montos:** números con 2 decimales como máximo (`1140.00`). Un abono o límite con más decimales (`1.999`) se rechaza con 400.
- **Búsqueda:** `buscar` no distingue mayúsculas ni tildes (`maria` encuentra `María`).

## Quién hace la petición

Mientras no exista el servicio de login, las operaciones que cambian datos llevan `idUsuario` en el cuerpo. El servicio valida que el usuario exista, esté activo y tenga el rol necesario. Usuarios del seed: `1` = Rafael (dueño), `2` = Kelvin (empleado).

## Errores

Todos los errores de reglas de negocio tienen la misma forma:

```json
{ "codigo": "LIMITE_EXCEDIDO", "mensaje": "Límite de crédito excedido: ..." }
```

| HTTP | Códigos posibles |
|---|---|
| 400 | `DATOS_INVALIDOS`, `ABONO_INVALIDO` |
| 403 | `PERMISO_DENEGADO`, `AUTORIZACION_INVALIDA` |
| 404 | `NO_ENCONTRADO` |
| 409 | `LIMITE_EXCEDIDO`, `SIN_EXISTENCIA`, `CLIENTE_INACTIVO`, `DATOS_INVALIDOS` (cédula repetida) |
| 500 | `ERROR_INTERNO` (error no previsto; el detalle queda solo en la consola del servidor) |

Si falta un campo obligatorio o tiene formato incorrecto, ASP.NET responde **400** con `errors` por campo (formato estándar *ProblemDetails*), con los mensajes en español.

## Resumen de endpoints

| Método | Ruta | Caso de uso | Quién |
|---|---|---|---|
| GET | `/api/clientes?buscar=texto` | Buscar clientes | Todos |
| GET | `/api/clientes/{id}` | Ver un cliente | Todos |
| POST | `/api/clientes` | CU-F01 Registrar cliente | Empleado o dueño |
| PUT | `/api/clientes/{id}` | Editar cliente | Empleado o dueño |
| PUT | `/api/clientes/{id}/limite` | CU-F05 Definir límite de crédito | **Solo dueño** |
| GET | `/api/clientes/{id}/estado-cuenta` | CU-F04 Estado de cuenta | Todos |
| GET | `/api/clientes/atrasados` | CU-F06 Clientes con atraso | Todos (pensado para el dueño) |
| POST | `/api/fiado/ventas` | CU-F02 Fiar una venta | Empleado o dueño |
| POST | `/api/fiado/abonos` | CU-F03 Registrar abono | Empleado o dueño |
| GET | `/api/fiado/saldo-en-la-calle` | Total fiado en la calle | Todos |

---

## GET `/api/clientes`

Lista clientes con su saldo. Parámetro opcional `buscar` (nombre, teléfono o cédula).

`GET /api/clientes?buscar=ram`

```json
[
  {
    "idCliente": 4,
    "nombre": "Ramón Batista",
    "cedula": "001-4567890-4",
    "telefono": "809-555-0104",
    "direccion": "Callejón 2 #4, Los Mina",
    "activo": true,
    "fechaRegistro": "2026-08-29T15:00:00Z",
    "limiteCredito": 1000.00,
    "saldo": 1140.00,
    "disponible": 0.00
  }
]
```

## GET `/api/clientes/{id}`

Mismo formato que un elemento de la lista. `404` si no existe.

## POST `/api/clientes` — Registrar cliente

El límite **no** se envía: se asigna el límite inicial de la tabla `configuracion`.

Entrada:

| Campo | Tipo | Obligatorio | Nota |
|---|---|---|---|
| idUsuario | int | sí | Quien registra |
| nombre | string | sí | 2 a 100 caracteres |
| cedula | string | no | Formato `000-0000000-0`, única |
| telefono | string | no | |
| direccion | string | no | |

```json
{ "idUsuario": 2, "nombre": "Pedro Sánchez", "telefono": "809-555-0199", "direccion": "C/ 3 #5" }
```

Salida `201 Created` (cabecera `Location: /api/clientes/11`):

```json
{ "idCliente": 11, "nombre": "Pedro Sánchez", "cedula": null, "telefono": "809-555-0199",
  "direccion": "C/ 3 #5", "activo": true, "fechaRegistro": "2026-11-27T14:30:00Z",
  "limiteCredito": 1000.00, "saldo": 0, "disponible": 1000.00 }
```

## PUT `/api/clientes/{id}` — Editar cliente

Entrada: `idUsuario`, `nombre`, `cedula`, `telefono`, `direccion`, `activo` (bool, opcional: si no se envía, el cliente sigue activo o inactivo como estaba). No cambia el límite.

```json
{ "idUsuario": 2, "nombre": "Pedro Sánchez", "telefono": "829-555-0000", "direccion": "C/ 3 #5", "activo": true }
```

Salida `200`: el cliente actualizado (mismo formato que GET).

## PUT `/api/clientes/{id}/limite` — Definir límite (solo dueño)

```json
{ "idUsuario": 1, "nuevoLimite": 2000.00 }
```

Salida `200`:

```json
{ "idCliente": 4, "limiteAnterior": 1000.00, "limiteNuevo": 2000.00,
  "saldo": 1140.00, "disponible": 860.00, "aviso": null }
```

Si `idUsuario` es un empleado → `403 PERMISO_DENEGADO`. Si el nuevo límite queda por debajo del saldo se guarda igual y `aviso` lo explica.

## GET `/api/clientes/{id}/estado-cuenta`

`GET /api/clientes/2/estado-cuenta`

```json
{
  "cliente": { "idCliente": 2, "nombre": "José Peña", "limiteCredito": 2000.00, "saldo": 620.00, "disponible": 1380.00, "...": "..." },
  "totalFiado": 1020.00,
  "totalAbonado": 400.00,
  "excedeLimite": false,
  "enAtraso": true,
  "diasSinPagar": 25,
  "fechaReferencia": "2026-11-02T14:30:00Z",
  "diasParaAtraso": 15,
  "movimientos": [
    { "fecha": "2026-10-18T14:30:00Z", "tipo": "fiado", "idReferencia": 3,
      "descripcion": "2 x Cerveza 650 ml, 1 x Salami 1 lb", "monto": 500.00, "saldoDespues": 500.00 },
    { "fecha": "2026-10-28T14:30:00Z", "tipo": "fiado", "idReferencia": 4,
      "descripcion": "3 x Arroz selecto 1 lb, 2 x Habichuelas rojas 1 lb, 1 x Aceite vegetal 32 oz", "monto": 520.00, "saldoDespues": 1020.00 },
    { "fecha": "2026-11-02T14:30:00Z", "tipo": "abono", "idReferencia": 3,
      "descripcion": "Abono: Abono parcial", "monto": 400.00, "saldoDespues": 620.00 }
  ]
}
```

`diasSinPagar` y `fechaReferencia` son `null` si el cliente no debe nada.

## GET `/api/clientes/atrasados`

```json
{
  "diasParaAtraso": 15,
  "cantidadAtrasados": 3,
  "totalEnAtraso": 1761.00,
  "totalEnLaCalle": 3915.00,
  "clientes": [
    { "idCliente": 7, "nombre": "Yesenia Mota", "telefono": "809-555-0107", "saldo": 491.00,
      "fechaReferencia": "2026-10-08T14:30:00Z", "diasSinPagar": 50,
      "mensajeRecordatorio": "Saludos, Yesenia Mota. Le recordamos que tiene un balance pendiente de RD$491.00 en el colmado. Han pasado 50 días sin abonar a su cuenta. Puede pasar a pagar cuando guste. ¡Gracias por preferirnos!" },
    { "idCliente": 3, "nombre": "Ana Lucía Familia", "saldo": 650.00, "diasSinPagar": 30, "...": "..." },
    { "idCliente": 2, "nombre": "José Peña", "saldo": 620.00, "diasSinPagar": 25, "...": "..." }
  ]
}
```

Ordenado de más días a menos. El recordatorio se envía a mano (WhatsApp o llamada).

## POST `/api/fiado/ventas` — Fiar una venta

El front manda **solo producto y cantidad**; el precio lo toma el servicio de la base.

| Campo | Tipo | Obligatorio | Nota |
|---|---|---|---|
| idUsuario | int | sí | Quien vende (empleado o dueño) |
| idCliente | int | sí | |
| productos | lista | sí | Al menos uno: `{ idProducto, cantidad }` |
| idUsuarioAutoriza | int | no | Solo si pasa el límite: id de un **dueño** |
| nota | string | no | |

Ejemplo dentro del límite:

```json
{ "idUsuario": 2, "idCliente": 6,
  "productos": [ { "idProducto": 1, "cantidad": 2 }, { "idProducto": 9, "cantidad": 1 } ] }
```

Salida `201`:

```json
{
  "idVenta": 18, "idCliente": 6, "cliente": "Luis Germán", "fecha": "2026-11-27T14:30:00Z",
  "total": 170.00, "saldoAnterior": 405.00, "saldoNuevo": 575.00,
  "limiteCredito": 2500.00, "disponible": 1925.00,
  "excedeLimite": false, "autorizadaPor": null, "aviso": null,
  "productos": [
    { "idProducto": 1, "producto": "Arroz selecto 1 lb", "cantidad": 2, "precioUnitario": 40.00, "subtotal": 80.00 },
    { "idProducto": 9, "producto": "Leche entera 1 L", "cantidad": 1, "precioUnitario": 90.00, "subtotal": 90.00 }
  ]
}
```

Si pasa el límite y no viene `idUsuarioAutoriza` → `409`:

```json
{ "codigo": "LIMITE_EXCEDIDO",
  "mensaje": "Límite de crédito excedido: Ramón Batista debe RD$1,140.00 y su límite es RD$1,000.00. Con esta venta de RD$250.00 quedaría en RD$1,390.00 (RD$390.00 por encima). Solo el dueño puede autorizar la excepción." }
```

Para autorizar, el front repite la misma petición agregando `"idUsuarioAutoriza": 1`. La respuesta trae `"excedeLimite": true` y `"autorizadaPor": 1`.

Si el cliente está atrasado, la venta se registra igual y `aviso` dice cuántos días lleva sin abonar.

## POST `/api/fiado/abonos` — Registrar abono

```json
{ "idUsuario": 2, "idCliente": 2, "monto": 200.00, "nota": "Pagó en efectivo" }
```

Salida `201`:

```json
{ "idAbono": 9, "idCliente": 2, "cliente": "José Peña", "fecha": "2026-11-27T14:30:00Z",
  "saldoAnterior": 620.00, "monto": 200.00, "saldoNuevo": 420.00, "cuentaSaldada": false }
```

`400 ABONO_INVALIDO` si el monto es ≤ 0, mayor que el saldo, o el cliente no debe nada.

## GET `/api/fiado/saldo-en-la-calle`

```json
{ "totalEnLaCalle": 3915.00, "clientesConSaldo": 8, "fechaConsulta": "2026-11-27T14:30:00Z" }
```

## Notas para otros módulos

- **Cierre diario:** puede leer directo de la base las ventas con `tipo = 'fiado'` y la tabla `abonos` del día, o usar la vista `vista_saldos_clientes`.
- **Venta de contado (Miguel):** usa la misma tabla `ventas` con `tipo = 'contado'`. Fiar una venta ya descuenta existencia de `productos`.
