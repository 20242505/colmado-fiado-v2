<!-- Responsable: Pedro Eusebio. Casos de uso de registrar gasto, cierre diario, iniciar sesión y gestionar usuarios. -->
# Casos de uso — Cierre diario, gastos, login y usuarios

Responsable: Pedro Eusebio. Servicio: `servicios/cierre_usuarios/` (Python + FastAPI, puerto **5003**).
Pantallas: `frontend/login.html`, `frontend/usuarios.html`, `frontend/cierre_diario.html`.

| Código | Caso de uso | Actor principal | Endpoint |
|---|---|---|---|
| CU-U01 | Iniciar sesión | Empleado o dueño | `POST /auth/login` |
| CU-U02 | Gestionar usuarios | Dueño | `GET/POST /usuarios`, `PUT /usuarios/{id}` |
| CU-C01 | Registrar gasto | Empleado o dueño | `POST /gastos` |
| CU-C02 | Realizar cierre diario (*incluye* Calcular ganancia) | Dueño | `GET /cierres/resumen`, `POST /cierres` |

Errores: siempre JSON `{ "codigo", "mensaje" }`, igual que fiado e inventario.

---

## CU-U01 — Iniciar sesión

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** que solo entre al sistema gente autorizada y que cada operación quede a nombre de quien la hizo.
2. **Empleado:** entrar rápido para atender, con solo usuario y contraseña.
3. **Cliente con fiado:** que nadie ajeno pueda cambiar su deuda.
4. **Familia del dueño:** que el dinero del negocio esté protegido de usos no autorizados.
5. **Proveedor:** que los pagos y compras registrados sean confiables.

**Precondiciones:** el usuario existe y está activo.

**Postcondiciones:** la pestaña del navegador guarda la sesión (id, nombre y rol). Todas las operaciones siguientes se registran con ese `id_usuario`.

**Escenario principal:**
1. El usuario abre `login.html`.
2. Escribe su usuario y contraseña y confirma.
3. El sistema busca el usuario (sin importar mayúsculas) y compara la contraseña con su hash PBKDF2.
4. El sistema devuelve sus datos y rol.
5. El front guarda la sesión y lo lleva a su pantalla: el dueño al cierre diario, el empleado a la caja.

**Flujos alternativos:**
- **3a. Usuario o contraseña incorrectos:** «Usuario o contraseña incorrectos» (401, `CREDENCIALES_INVALIDAS`). No se dice cuál de los dos falló, para no revelar qué usuarios existen.
- **3b. Usuario desactivado:** «Este usuario está desactivado» (403, `USUARIO_INACTIVO`).
- **Cualquier pantalla sin sesión:** el front redirige a `login.html`.

---

## CU-U02 — Gestionar usuarios

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** dar de alta empleados nuevos y quitar el acceso a quien ya no trabaja, sin perder su historial.
2. **Empleado:** tener su propia cuenta para que no se le culpe por operaciones de otro.
3. **Cliente con fiado:** que solo personal autorizado le fíe.
4. **Familia del dueño:** que siempre haya al menos un dueño capaz de administrar.
5. **Proveedor:** que las compras queden a nombre de una persona identificable.

**Precondiciones:** sesión iniciada como dueño activo.

**Postcondiciones:** el usuario queda creado o cambiado. La contraseña se guarda solo como hash con sal; nunca en texto.

**Escenario principal (crear):**
1. El dueño abre «Usuarios» y elige «Nuevo usuario».
2. Escribe nombre, usuario, contraseña (mínimo 6 caracteres) y rol (dueño o empleado).
3. El sistema verifica que quien lo pide es dueño activo.
4. El sistema guarda el usuario con la contraseña hasheada.
5. El usuario aparece en la lista y ya puede iniciar sesión.

**Flujos alternativos:**
- **3a. Quien lo pide no es dueño:** 403 `PERMISO_DENEGADO`. En el front, el botón aparece deshabilitado para empleados.
- **4a. Nombre de usuario repetido:** 409 `DUPLICADO`.
- **Editar (variante):** cambia nombre, usuario, rol o estado. Contraseña vacía = no cambia.
- **Desactivar (variante):** el usuario no se borra (su historial de ventas lo necesita); solo se marca inactivo y ya no puede entrar.
- **Quitar al último dueño activo:** 409 `ULTIMO_DUENO`. Debe quedar al menos uno.

---

## CU-C01 — Registrar gasto

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** saber en qué se va el dinero de la caja.
2. **Familia del dueño:** separar lo que se saca para la casa de lo que gasta el negocio.
3. **Empleado:** justificar el dinero que sale de la caja en su turno.
4. **Proveedor:** que pagos menores (transporte, hielo) queden registrados.
5. **Cliente:** indirecto: un negocio ordenado sigue abierto y sigue fiando.

**Precondiciones:** sesión iniciada; el día de hoy no está cerrado.

**Postcondiciones:** el gasto queda con la hora actual y entra en el cierre de hoy.

**Escenario principal:**
1. El usuario pulsa «Registrar gasto».
2. Escribe descripción, tipo (**negocio** o **casa**) y monto.
3. El sistema valida el monto (mayor que 0, máximo 2 decimales).
4. El sistema guarda el gasto y el resumen del día se actualiza.

**Flujos alternativos:**
- **3a. Monto inválido:** 422 `DATOS_INVALIDOS`.
- **Día ya cerrado:** 409 `DIA_CERRADO`.

---

## CU-C02 — Realizar cierre diario (*incluye* Calcular ganancia)

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** saber cuánto vendió, cuánto ganó y si la caja cuadra.
2. **Empleado:** demostrar que el efectivo de su turno está completo.
3. **Familia del dueño:** ver cuánto dinero salió para la casa.
4. **Proveedor:** que el colmado sepa con qué dinero cuenta para pagarle.
5. **Cliente con fiado:** el fiado del día queda visible aparte, no se confunde con efectivo.

**Precondiciones:** sesión de dueño; el día no está cerrado; la fecha no es futura.

**Postcondiciones:** queda una fila en `cierres_diarios` con todos los totales, el efectivo contado y la diferencia. Ese día ya no se puede volver a cerrar.

**Escenario principal:**
1. El dueño abre «Cierre diario». El sistema muestra el resumen de hoy (hora de República Dominicana).
2. El sistema **calcula** (caso incluido):
   - ventas de contado y ventas fiadas;
   - abonos cobrados;
   - costo de la mercancía vendida = cantidad × precio de compra;
   - **ganancia** = ventas (contado + fiado) − costo − gastos del **negocio** (lo de la casa no es gasto del negocio);
   - **efectivo esperado** = contado + abonos − todos los gastos pagados de la caja.
3. El dueño cuenta el efectivo y lo escribe; el sistema muestra sobrante, faltante o cuadrado.
4. El dueño confirma el cierre.
5. El sistema guarda el cierre y bloquea el día.

**Flujos alternativos:**
- **1a. Consultar otro día:** se elige la fecha; si ya está cerrado se muestra lo guardado en modo lectura.
- **3a. Efectivo negativo:** no se permite.
- **4a. Lo intenta un empleado:** 403 `PERMISO_DENEGADO`.
- **4b. El día ya está cerrado** (o dos cierres a la vez): 409 `DIA_CERRADO`.
- **4c. Fecha futura:** 400 `DATOS_INVALIDOS`.
