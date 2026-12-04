<!-- Responsable: Miguelangel. Casos de uso de inventario, ventas de contado y proveedores en el formato acordado. -->
# Casos de uso — Inventario, ventas de contado y proveedores

Responsable: Miguel Ángel. Servicio: `servicios/inventario_ventas_proveedores/` (Python + FastAPI, puerto **5002**, documentación en `/docs`).
Pantallas: `frontend/inventario.html` (Pedro) y el catálogo de `frontend/venta_caja.html` (Ian).

| Código | Caso de uso | Actor principal | Endpoint |
|---|---|---|---|
| CU-I01 | Registrar venta de contado (*incluye* Actualizar inventario) | Empleado o dueño | `POST /ventas/contado` |
| CU-I02 | Gestionar productos y precios | Dueño | `/api/productos`, `/api/productos/categorias`, `/api/productos/{id}/stock/ajustar` |
| CU-I03 | Consultar alertas de reposición | Dueño | `GET /productos/reposicion/pendientes` |
| CU-I04 | Registrar compra a proveedor | Dueño | `POST /proveedores/{id}/compras` |
| CU-I05 | Registrar pago a proveedor | Dueño | `POST /proveedores/{id}/pagos` |

Errores: JSON `{ "codigo", "mensaje" }`, igual que los demás servicios.

---

## CU-I01 — Registrar venta de contado (*incluye* Actualizar inventario)

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** que cada venta descuente la existencia y entre al cierre del día.
2. **Empleado:** cobrar rápido sin calcular a mano.
3. **Cliente:** pagar el precio correcto.
4. **Proveedor:** que el colmado sepa a tiempo cuándo pedirle mercancía.
5. **Familia del dueño:** que las ventas queden registradas y no se pierda dinero.

**Precondiciones:** sesión iniciada; los productos existen y están activos.

**Postcondiciones:** queda la venta (tipo `contado`) con su detalle; la existencia de cada producto baja.

**Escenario principal:**
1. El usuario agrega productos y cantidades.
2. El sistema junta líneas repetidas del mismo producto.
3. El sistema toma el **precio de la base de datos** (el cliente nunca manda el precio).
4. El sistema verifica existencia suficiente.
5. El sistema guarda la venta y, en la misma transacción, descuenta la existencia con un `UPDATE ... WHERE existencia >= cantidad` (no se puede vender lo que no hay, aunque dos cajas vendan a la vez).

**Flujos alternativos:**
- **4a. No hay suficiente:** 409 `SIN_EXISTENCIA`; no se guarda nada.
- **Producto inexistente o inactivo:** 404 `NO_ENCONTRADO`.

---

## CU-I02 — Gestionar productos y precios

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** mantener precios de compra y venta al día para saber su margen.
2. **Empleado:** encontrar los productos por nombre o código.
3. **Cliente:** precios consistentes.
4. **Proveedor:** que los costos registrados sean los reales.
5. **Familia del dueño:** que el valor del inventario se conozca.

**Precondiciones:** sesión de dueño.

**Postcondiciones:** el producto queda creado o actualizado.

**Escenario principal:**
1. El dueño abre «Inventario» y elige «Nuevo producto» o edita uno.
2. Escribe código, nombre, categoría, precios, existencia y mínimo.
3. Si la categoría no existe, el front la crea.
4. El sistema valida (precio de venta > 0, 2 decimales máximo) y guarda.

**Flujos alternativos:**
- **4a. Código repetido:** 409 `DUPLICADO`.
- **Cambiar existencia:** no se edita directo; se registra un **ajuste** de ENTRADA o SALIDA con motivo.
- **Eliminar:** el producto se marca inactivo (las ventas pasadas lo siguen necesitando).

---

## CU-I03 — Consultar alertas de reposición

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** enterarse antes de que se acabe lo que más se vende.
2. **Cliente:** encontrar lo que busca.
3. **Proveedor:** recibir pedidos a tiempo.
4. **Empleado:** no tener que decir «se acabó».
5. **Familia del dueño:** no perder ventas.

**Precondiciones:** productos con existencia mínima definida.

**Postcondiciones:** ninguna (solo consulta).

**Escenario principal:**
1. El dueño pide las alertas.
2. El sistema lista productos activos con existencia ≤ mínima, marca los agotados.
3. Sugiere cuánto pedir: llevar la existencia al doble del mínimo.

---

## CU-I04 — Registrar compra a proveedor

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** saber qué compró, cuánto debe y cuándo vence.
2. **Proveedor:** que su factura quede registrada.
3. **Empleado:** ver la mercancía nueva disponible.
4. **Cliente:** que haya producto.
5. **Familia del dueño:** saber qué deudas tiene el negocio.

**Precondiciones:** proveedor y productos existen.

**Postcondiciones:** queda la compra (estado `pendiente`) con su detalle; la existencia sube.

**Escenario principal:**
1. El dueño elige el proveedor y agrega productos, cantidades y costo unitario.
2. Opcional: fecha de vencimiento del pago.
3. El sistema calcula el total, guarda la compra y suma la existencia.

**Flujos alternativos:**
- **Sin productos:** 400 `DATOS_INVALIDOS`.
- **Proveedor o producto inexistente:** 404 `NO_ENCONTRADO`.

---

## CU-I05 — Registrar pago a proveedor

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** abonar o saldar una compra y saber cuánto falta.
2. **Proveedor:** cobrar y que el pago quede registrado.
3. **Familia del dueño:** saber cuánto dinero salió.
4. **Empleado:** no aplica directamente.
5. **Cliente:** indirecto: un colmado al día con su proveedor sigue surtido.

**Precondiciones:** la compra existe y pertenece a ese proveedor.

**Postcondiciones:** queda el pago; la compra pasa a `parcial` o `pagada`.

**Escenario principal:**
1. El dueño elige la compra e indica el monto.
2. El sistema **bloquea la fila de la compra** (`FOR UPDATE`) para que dos pagos a la vez no se pasen.
3. Calcula lo pendiente con `Decimal` (sin errores de redondeo).
4. Guarda el pago y actualiza el estado.

**Flujos alternativos:**
- **Compra ya pagada:** 409 `PAGO_INVALIDO`.
- **Monto mayor que lo pendiente:** 400 `PAGO_INVALIDO`.
