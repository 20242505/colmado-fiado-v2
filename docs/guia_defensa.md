# Guía para la defensa del proyecto

Esta guía es para estudiar y presentar. Cada uno debe poder explicar **su parte** y responder
lo básico de **todo el sistema**. Al final hay un guion de demostración y preguntas probables.

---

## 1. El proyecto en 30 segundos

> Un sistema para colmados dominicanos que reemplaza la **libreta del fiado**. Controla cuánto debe
> cada cliente y no lo deja pasar de su límite, avisa qué productos se están acabando y hace el
> **cierre del día** separando el dinero del negocio del de la casa. El dueño puede dejar a un
> empleado atendiendo con permisos limitados.

**Problemas que resuelve** (README, tabla de problemas):
1. Fiado en libreta → saldo, historial y límite por cliente.
2. Se agota lo que más se vende → alertas de reposición.
3. No saben cuánto ganan → cierre diario con ganancia, gastos de negocio y de casa aparte.
4. El dueño tiene que estar siempre → roles: el empleado fía dentro del límite, el dueño autoriza excepciones.
5. Deudas con proveedores de memoria → compras, pagos y estado de cada compra.

**Actores:** Dueño (principal) y Empleado/cajero. **Interesados:** cliente con fiado, proveedor, familia del dueño.

---

## 2. Arquitectura (cómo está armado)

```
 Navegador: frontend/ (HTML + CSS + JS puro, Live Server :5500)
        │ fetch + JSON
        ├──────────────► Fiado y clientes      C#  ASP.NET Core + EF Core   :5001   (Eddian)
        ├──────────────► Inventario/ventas/prov Python FastAPI + SQLAlchemy :5002   (Miguel)
        └──────────────► Cierre, gastos, login  Python FastAPI + SQLAlchemy :5003   (Pedro)
                                   │ los tres leen DATABASE_URL
                                   ▼
                     SQL Server 2022 en Docker (:1433) — una sola base: db/schema.sql
```

Qué decir:
- **Un servicio REST por módulo**, cada uno en su lenguaje y puerto. Se comunican solo a través de la
  **misma base de datos**; el front habla con los tres por HTTP/JSON.
- **Una sola fuente de verdad** para las tablas: `db/schema.sql`. Ningún servicio crea tablas.
- **La contraseña de la base nunca está en el código**: va en `DATABASE_URL` (archivo `.env`, que git no sube).
- **Mismo formato de error** en los tres: `{ "codigo": "...", "mensaje": "..." }`. El front muestra el `mensaje`.
- **Trabajo en equipo:** repositorio en GitHub, una carpeta por persona, y Live Share para compartir
  la base (puerto 1433) y los servicios mientras se programa juntos.

---

## 3. Base de datos (15 tablas + 1 vista)

`configuracion, roles, usuarios, clientes, categorias, productos, ventas, detalle_venta, abonos,
proveedores, compras, detalle_compra, pagos_proveedor, gastos, cierres_diarios` + vista `vista_saldos_clientes`.

Decisiones para defender (detalle en `docs/modelo_datos.md`, sección 2):
1. **El saldo no se guarda, se calcula** (ventas fiadas − abonos). Nunca queda desactualizado.
2. **Una sola tabla `ventas`** con `tipo` = `contado` o `fiado`.
3. **Abonos al saldo general**, como la libreta.
4. **Excepción al límite con responsable:** `excede_limite` + `autorizada_por`, con un `CHECK` que obliga a tener autorizador.
5. **Configuración en tabla** (límite inicial, días para atraso): se cambia sin recompilar.
6. **Precio guardado en el detalle:** si sube el arroz, las ventas viejas no cambian.
7. **Gastos `negocio` / `casa`** → el problema 3.
8. **Dinero en `DECIMAL(12,2)`**, nunca `float`.
9. **Fechas en UTC**; se convierten a hora de RD (UTC−4) para mostrar y para decidir a qué día pertenece cada venta.

---

## 4. Cada módulo

### 4.1 Fiado y clientes — Eddian (C#, :5001)
- Casos: CU-F01 a CU-F06 (`docs/casos_de_uso_fiado.md`). Reglas R1–R8 (`docs/reglas_fiado.md`).
- **Regla clave R3:** se fía solo si `saldo + venta ≤ límite`. Si no, se rechaza; solo el **dueño** puede autorizar la excepción (R4) y queda guardado quién.
- **Atraso (R6):** saldo > 0 y más de N días sin abonar.
- Capas: `Controladores` (HTTP) → `Servicios` (reglas) → `Datos` (EF Core) → SQL Server. DTOs separan el JSON de las entidades.
- **27 pruebas automáticas (xUnit)**: `dotnet test`.

### 4.2 Inventario, ventas de contado y proveedores — Miguel (Python, :5002)
- Casos CU-I01 a CU-I05 (`docs/casos_de_uso_inventario_ventas_proveedores.md`).
- La venta **toma el precio de la base**, nunca del navegador (si no, alguien podría vender a RD$1).
- Reposición: productos con existencia ≤ mínima; sugiere llevarla al doble del mínimo.
- Compras suben existencia; pagos a proveedor no pueden pasar de lo pendiente.
- Documentación automática en `http://localhost:5002/docs`.

### 4.3 Cierre diario, gastos, login y usuarios — Pedro (Python, :5003)
- Casos CU-U01, CU-U02, CU-C01, CU-C02 (`docs/casos_de_uso_cierre_y_usuarios.md`).
- **Contraseñas:** se guardan como hash **PBKDF2-SHA256 con sal** (200 000 iteraciones). Nunca en texto.
  El login da el mismo mensaje si falla el usuario o la clave (no revela qué usuarios existen).
- Siempre queda **al menos un dueño activo**. Los usuarios no se borran, se desactivan (su historial los necesita).
- **Fórmulas del cierre** (apréndanlas):
  - **Ganancia** = (ventas contado + ventas fiado) − costo de la mercancía − gastos del **negocio**.
  - **Efectivo esperado** en caja = ventas contado + abonos cobrados − todos los gastos pagados de la caja.
  - **Diferencia** = efectivo contado − efectivo esperado (sobrante / faltante / cuadrado).
  - El fiado cuenta como venta (ganancia) pero **no entra a la caja** ese día; entra cuando el cliente abona.
  - Lo sacado «para la casa» baja la caja pero **no** es gasto del negocio.
- Un día cerrado no se puede volver a cerrar ni recibir más gastos.

### 4.4 Front end — Ian y Pedro (HTML + CSS + JS)
- Sin frameworks: `fetch` + JSON. `frontend/js/app.js` tiene lo común (formato de dinero y fecha, modales, sesión, llamadas a la API).
- **Ian:** `clientes.html`, `estado_cuenta.html`, `venta_caja.html` (fiar por catálogo, abonar, autorización del dueño cuando se pasa del límite).
- **Pedro:** `login.html`, `inventario.html`, `usuarios.html`, `cierre_diario.html`.
- Toda página sin sesión redirige a login. La sesión guarda `id_usuario`, que se manda en cada operación.
- Accesibilidad: etiquetas, foco en modales, navegación con teclado.

### 4.5 Diagramas — Ian
- `docs/diagrama_casos_de_uso.md`: actores, casos y relaciones *incluye* / *extiende*
  (Fiar una venta **incluye** Verificar límite y **se extiende** a Rechazar por límite excedido;
  Venta de contado **incluye** Actualizar inventario; Cierre diario **incluye** Calcular ganancia).
- `docs/modelo_datos.md`: diagrama entidad-relación.

---

## 5. Lo técnico que impresiona (y por qué lo hicimos)

Una revisión externa (ingeniero conocido de Miguel) encontró fallos reales y los corregimos:

| Problema | Ejemplo | Solución |
|---|---|---|
| **Ventas simultáneas** | 20 ventas a la vez de 1 arroz solo bajaban 2 unidades | `UPDATE ... SET existencia = existencia - n WHERE existencia >= n` (atómico) |
| **Abonos/fiados simultáneos** | dos abonos del saldo completo dejaban saldo negativo | Se **bloquea la fila del cliente** (`UPDLOCK`) dentro de una transacción |
| **Errores de decimales** | 0.10 + 0.20 en `float` no daba 0.30 y la deuda nunca quedaba pagada | `decimal` en C# y `Decimal` en Python; máximo 2 decimales |
| **Precio desde el navegador** | se podía mandar el precio que uno quisiera | el precio sale siempre de la base |
| **Errores con stack trace** | un dato raro devolvía error 500 con detalles internos | manejo central de errores → `{codigo, mensaje}` |
| **Búsqueda con tildes** | buscar «maria» no encontraba «María» | intercalación `Latin1_General_CI_AI` |

Todo se probó **antes y después** contra la base real.

---

## 6. Guion de demostración (8–10 minutos)

Antes de clase: Docker abierto, `docker compose up -d`, los 3 servicios corriendo y Live Server.
Si la base tiene datos de pruebas, recargarla: `db\cargar_base.ps1` (debe mostrar `3915.00`).

1. **Login como empleado** (`kelvin` / `kelvin123`) → entra a la **Caja**.
2. **Fiar una venta** a un cliente dentro del límite → el saldo sube.
3. **Intentar fiar por encima del límite** → el sistema lo rechaza y pide autorización del dueño.
4. **Abono** parcial → el saldo baja. Abrir **Estado de cuenta** y mostrar el historial.
5. **Clientes:** buscar «maria» (sin tilde) y encontrar «María». Mostrar clientes con atraso.
6. **Cerrar sesión y entrar como dueño** (`rafael` / `rafael123`) → entra al **Cierre diario**.
7. **Inventario:** mostrar productos con stock bajo y agotados.
8. **Registrar un gasto** de casa y uno de negocio; mostrar cómo cambian efectivo esperado y ganancia.
9. Escribir el efectivo contado → **sobrante/faltante** → **cerrar el día**.
10. **Usuarios:** crear un empleado nuevo e iniciar sesión con él.

---

## 7. Preguntas probables

- **¿Por qué tres servicios y no uno?** Cada integrante trabaja su módulo en su lenguaje sin pisar a los demás; comparten la base y el formato JSON.
- **¿Por qué el saldo no es una columna?** Porque se calcula de ventas y abonos y así nunca queda desactualizado.
- **¿Qué pasa si dos cajeros venden el último producto a la vez?** Solo uno lo logra: la resta es atómica con condición; el otro recibe «Ya no hay suficiente».
- **¿Cómo se guardan las contraseñas?** Hash PBKDF2-SHA256 con sal aleatoria; no se pueden leer ni recuperar.
- **¿Puede un empleado pasarse del límite?** No; solo con autorización de un dueño, y queda registrado quién autorizó.
- **¿Por qué `DECIMAL` y no `float`?** El `float` no representa exacto 0.10; con dinero eso da diferencias de centavos.
- **¿Qué es UTC y por qué?** Hora universal; todos guardan igual y se convierte a hora de RD (UTC−4) al mostrar y al decidir el día del cierre.
- **¿Qué quedó fuera?** Facturación NCF/DGII, pagos electrónicos, varias sucursales, app móvil, anular ventas/abonos (hoy se corrige con un movimiento nuevo).
- **¿Cómo se prueba?** `dotnet test` (27 pruebas de fiado) y pruebas manuales/de concurrencia contra la base real.

---

## 8. Quién explica qué

| Integrante | Explica |
|---|---|
| **Eddian** | Problema, arquitectura, base de datos, módulo de fiado y reglas, concurrencia |
| **Miguel** | Inventario, ventas de contado, proveedores, reposición |
| **Ian** | Diagrama de casos de uso, pantallas de clientes, estado de cuenta y caja |
| **Pedro** | Login y usuarios (contraseñas), cierre diario (fórmulas), inventario en pantalla, demo |
