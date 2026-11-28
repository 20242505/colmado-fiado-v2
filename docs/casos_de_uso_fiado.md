# Casos de uso — Módulo de fiado y clientes

Responsable: Eddian Hernández.
Reglas de negocio referidas (R1…R8, D1…D15): ver [reglas_fiado.md](reglas_fiado.md).
Endpoints que implementan cada caso: ver [api_fiado.md](api_fiado.md).

| Código | Caso de uso | Actor principal |
|---|---|---|
| CU-F01 | Registrar cliente | Empleado o dueño |
| CU-F02 | Fiar una venta | Empleado o dueño |
| CU-F03 | Registrar abono de fiado | Empleado o dueño |
| CU-F04 | Consultar estado de cuenta del cliente | Empleado o dueño |
| CU-F05 | Definir límite de crédito | Dueño |
| CU-F06 | Ver clientes con atraso y enviar recordatorio | Dueño |

Relaciones con otros casos (diagrama de Ian):
- CU-F02 **incluye** «Verificar límite de crédito».
- CU-F02 **se extiende** a «Rechazar por límite excedido».

---

## CU-F01 — Registrar cliente

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** tener a cada cliente de fiado identificado con nombre y teléfono, y que empiece con un límite controlado para no perder dinero.
2. **Empleado:** registrar al cliente rápido, sin papeles, mientras atiende la fila.
3. **Cliente con fiado:** poder comprar fiado en el colmado y que sus datos queden bien escritos para que no lo confundan con otro.
4. **Proveedor:** que el colmado no se descapitalice fiando sin control y pueda pagarle a tiempo.
5. **Familia del dueño:** que el dinero de la casa no se pierda en fiados a personas que nadie sabe quiénes son.

**Precondiciones:**
- El usuario inició sesión (empleado o dueño activo).
- El cliente no está registrado (se busca primero por nombre o teléfono).

**Postcondiciones:**
- El cliente queda guardado como activo, con saldo 0.
- Su límite de crédito es el **límite inicial** configurado (R2).
- El cliente puede recibir fiado desde ese momento.

**Escenario principal:**
1. El cliente pide que le fíen por primera vez.
2. El usuario abre la pantalla de clientes y busca al cliente por nombre o teléfono.
3. El sistema indica que no existe.
4. El usuario elige «Registrar cliente».
5. El usuario escribe nombre, teléfono, dirección y, si el cliente la da, la cédula.
6. El usuario confirma.
7. El sistema valida que el nombre no esté vacío y que la cédula, si viene, no esté repetida.
8. El sistema lee el límite inicial de la configuración y lo asigna al cliente.
9. El sistema guarda el cliente y muestra su ficha con saldo RD$0.00 y su límite.

**Flujos alternativos:**
- **3a. El cliente ya existe:** el sistema muestra su ficha. Termina el caso (se puede pasar a CU-F02 o CU-F04).
- **7a. Falta el nombre:** el sistema muestra «El nombre del cliente es obligatorio» y vuelve al paso 5.
- **7b. Cédula repetida:** el sistema muestra «Ya existe un cliente con esa cédula» y el nombre de ese cliente. El usuario corrige o cancela.
- **7c. Cédula con formato inválido:** el sistema pide el formato `000-0000000-0` y vuelve al paso 5.
- **Editar cliente (variante):** desde la ficha, el usuario cambia nombre, teléfono, dirección, cédula o lo marca inactivo. El límite **no** se cambia aquí (D12).

---

## CU-F02 — Fiar una venta

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** que solo se fíe dentro del límite de cada cliente; que si se hace una excepción, sea él quien la autorice y quede guardado; que el monto entre al cierre del día.
2. **Empleado:** fiar sin tener que llamar al dueño cada vez, sabiendo al instante si el cliente puede o no, y quedar cubierto si el sistema lo rechaza.
3. **Cliente con fiado:** llevarse lo que necesita aunque no tenga efectivo, y que se le anote exactamente lo que compró y a qué precio.
4. **Proveedor:** que el colmado mantenga flujo de dinero y no quede sin capital para pagarle.
5. **Familia del dueño:** que el dinero del hogar no se pierda en fiados sin control y se sepa cuánto hay en la calle.

**Precondiciones:**
- El usuario inició sesión (empleado o dueño activo).
- El cliente está registrado y activo.
- Los productos existen en el inventario y están activos.

**Postcondiciones:**
- La venta queda registrada con tipo `fiado`, el cliente, el usuario y el detalle (producto, cantidad, precio del momento).
- El saldo del cliente aumenta en el total de la venta.
- La existencia de cada producto se reduce en la cantidad vendida.
- El monto queda incluido en el cierre diario como venta a fiado.
- Si hubo excepción, queda guardado quién la autorizó.

**Escenario principal:**
1. El cliente lleva sus productos a la caja y pide que se los fíen.
2. El usuario selecciona «Venta a fiado» y busca al cliente.
3. El sistema muestra el cliente con su saldo, límite y disponible.
4. El usuario agrega cada producto con su cantidad.
5. El sistema toma el precio de venta de cada producto y calcula el total.
6. El usuario confirma la venta.
7. El sistema verifica que haya existencia suficiente de cada producto.
8. El sistema **verifica el límite de crédito** (include): saldo actual + total ≤ límite.
9. El sistema registra la venta y su detalle, y descuenta la existencia.
10. El sistema muestra el nuevo saldo y el disponible del cliente.
11. El usuario entrega los productos al cliente.

**Flujos alternativos:**
- **8a. Límite excedido (extend «Rechazar por límite excedido»):**
  1. El sistema rechaza la venta y muestra: cuánto debe, su límite, en cuánto quedaría y por cuánto se pasa.
  2. El usuario puede: quitar productos (vuelve al paso 4), cobrar parte de contado, o pedir autorización al dueño.
  3. Si el dueño autoriza, se identifica como autorizador y el usuario confirma de nuevo.
  4. El sistema verifica que el autorizador sea un dueño activo, registra la venta marcada como excepción y guarda quién autorizó. Continúa en el paso 10.
  5. Si el autorizador no es dueño, el sistema muestra «Solo el dueño puede autorizar fiar por encima del límite» y no registra nada.
- **3a. Cliente con atraso:** el sistema muestra un aviso: «Este cliente tiene X días sin abonar y debe RD$Y». La venta puede continuar si no pasa el límite (D8); el usuario aprovecha para recordarle que abone.
- **3b. Cliente nuevo (sin historial):** el sistema muestra saldo RD$0.00 y su límite inicial. La venta sigue normal; si el total pasa el límite inicial, aplica 8a.
- **3c. Cliente inactivo:** el sistema muestra «El cliente está inactivo y no puede recibir fiado». Termina el caso.
- **2a. Cliente no registrado:** se ejecuta CU-F01 y se vuelve al paso 3.
- **7a. Producto sin existencia suficiente:** el sistema muestra «No hay suficiente [producto]: hay N y se piden M». El usuario cambia la cantidad o quita el producto y vuelve al paso 4. No se registra nada hasta que todo esté disponible.

---

## CU-F03 — Registrar abono de fiado

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** que todo pago entre registrado, con fecha y quién lo recibió, y que el dinero esté en la caja al cierre.
2. **Empleado:** registrar el pago rápido y tener constancia de que entregó o recibió ese dinero.
3. **Cliente con fiado:** que se le rebaje exactamente lo que pagó y poder ver su nuevo saldo, sin discusiones de «yo ya te pagué».
4. **Proveedor:** que el colmado recupere efectivo para pagar sus facturas.
5. **Familia del dueño:** que el dinero que vuelve de la calle se cuente y no se pierda.

**Precondiciones:**
- El usuario inició sesión.
- El cliente está registrado y tiene saldo mayor que 0.

**Postcondiciones:**
- El abono queda guardado con cliente, usuario, fecha y monto.
- El saldo del cliente disminuye en el monto del abono (parcial o total).
- Si el saldo llega a 0, el cliente sale de la lista de atrasados.
- El abono queda incluido en el cierre diario.

**Escenario principal:**
1. El cliente llega a pagar parte o toda su deuda.
2. El usuario busca al cliente.
3. El sistema muestra su saldo actual.
4. El usuario elige «Registrar abono» y escribe el monto que recibe.
5. El sistema valida que el monto sea mayor que 0 y no mayor que el saldo.
6. El sistema guarda el abono y lo aplica al saldo general.
7. El sistema muestra el saldo anterior, el monto abonado y el saldo nuevo.
8. El usuario guarda el dinero en la caja y le dice el saldo nuevo al cliente.

**Flujos alternativos:**
- **3a. El cliente no debe nada:** el sistema muestra «El cliente no tiene saldo pendiente». Termina el caso.
- **5a. Monto mayor que el saldo:** el sistema muestra «El abono (RD$X) es mayor que el saldo (RD$Y)». El usuario corrige el monto (lo que sobra se devuelve como cambio). Vuelve al paso 4.
- **5b. Monto cero o negativo:** el sistema muestra «El monto del abono debe ser mayor que cero». Vuelve al paso 4.
- **6a. Abono que salda la deuda:** el saldo queda en RD$0.00 y el sistema muestra «Cuenta saldada».

---

## CU-F04 — Consultar estado de cuenta del cliente

**Actor principal:** Empleado o dueño.

**Interesados y objetivos:**
1. **Dueño:** ver cuánto le debe cada cliente, desde cuándo y cómo ha pagado, para decidir si seguir fiándole.
2. **Empleado:** responder al cliente cuánto debe sin tener que buscar en una libreta.
3. **Cliente con fiado:** conocer su saldo y revisar qué compró y qué pagó, para confiar en el colmado.
4. **Proveedor:** (indirecto) que el colmado conozca su dinero por cobrar y pueda planificar pagos.
5. **Familia del dueño:** que cualquier miembro autorizado pueda ver la situación del fiado sin depender de la memoria del dueño.

**Precondiciones:**
- El usuario inició sesión.
- El cliente está registrado.

**Postcondiciones:**
- No se modifica ningún dato (solo consulta).
- El usuario conoce saldo, límite, disponible, estado de atraso e historial.

**Escenario principal:**
1. El cliente pregunta cuánto debe (o el dueño quiere revisarlo).
2. El usuario busca al cliente y elige «Estado de cuenta».
3. El sistema calcula el saldo: ventas fiadas − abonos (R1).
4. El sistema muestra los datos del cliente, el límite, el saldo, el disponible y si está atrasado (con los días).
5. El sistema muestra el historial de movimientos ordenado por fecha: cada fiado y cada abono, con su monto y el saldo acumulado después de cada uno.
6. El usuario le informa al cliente.

**Flujos alternativos:**
- **2a. Cliente no encontrado:** el sistema muestra «No existe el cliente». El usuario puede registrarlo (CU-F01).
- **5a. Cliente sin movimientos:** el sistema muestra saldo RD$0.00 y el mensaje «Sin movimientos».
- **4a. Saldo mayor que el límite (excepción autorizada antes):** el disponible se muestra en RD$0.00 y se resalta que está por encima del límite.

---

## CU-F05 — Definir límite de crédito

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** decidir cuánto le fía a cada cliente según su confianza y su historial de pago.
2. **Empleado:** tener una regla clara para fiar sin consultar al dueño cada vez.
3. **Cliente con fiado:** que, si paga a tiempo, le suban el límite y pueda llevar más cuando lo necesite.
4. **Proveedor:** que el colmado no arriesgue de más el capital con que le paga.
5. **Familia del dueño:** limitar cuánto del dinero de la casa puede estar en la calle.

**Precondiciones:**
- El dueño inició sesión (rol `dueno`).
- El cliente está registrado.

**Postcondiciones:**
- El cliente queda con el nuevo límite.
- Las próximas ventas a fiado se verifican contra ese límite.

**Escenario principal:**
1. El dueño busca al cliente y abre su estado de cuenta.
2. El dueño revisa su saldo y su historial de pagos.
3. El dueño elige «Definir límite» y escribe el nuevo monto.
4. El sistema verifica que el usuario es dueño.
5. El sistema valida que el monto sea 0 o mayor.
6. El sistema guarda el nuevo límite.
7. El sistema muestra el límite anterior, el nuevo y el disponible.

**Flujos alternativos:**
- **4a. El usuario es empleado:** el sistema muestra «Solo el dueño puede cambiar el límite de crédito» y no cambia nada.
- **5a. Monto negativo:** el sistema muestra «El límite no puede ser negativo». Vuelve al paso 3.
- **6a. Nuevo límite menor que el saldo actual:** se guarda (D14) y el sistema avisa: «El cliente debe más que su nuevo límite; no podrá fiar hasta que abone».
- **3a. Límite 0:** equivale a no fiarle más a ese cliente.

---

## CU-F06 — Ver clientes con atraso y enviar recordatorio

**Actor principal:** Dueño.

**Interesados y objetivos:**
1. **Dueño:** saber quién lleva mucho tiempo sin pagar y cuánto dinero hay en la calle, para cobrar antes de que se pierda.
2. **Empleado:** saber a quién no conviene seguir fiándole y a quién recordarle que pase a pagar.
3. **Cliente con fiado:** recibir un recordatorio respetuoso antes de que la deuda crezca demasiado.
4. **Proveedor:** que el colmado recupere su dinero y pueda pagar sus facturas a tiempo.
5. **Familia del dueño:** recuperar dinero que es también del hogar.

**Precondiciones:**
- El dueño inició sesión.
- Están configurados los días para atraso (N).

**Postcondiciones:**
- El dueño conoce la lista de atrasados con saldo, días de atraso y teléfono.
- Tiene el texto del recordatorio listo para enviar a cada cliente.
- No se modifica ningún dato.

**Escenario principal:**
1. El dueño abre «Clientes con atraso».
2. El sistema lee N de la configuración.
3. El sistema busca los clientes con saldo > 0 y más de N días desde la fecha de referencia (último abono o primer fiado pendiente, R6 y D6).
4. El sistema muestra la lista ordenada por días de atraso (de mayor a menor), con nombre, teléfono, saldo, fecha de referencia y días.
5. El sistema muestra también el total adeudado por los atrasados y el **total fiado en la calle** de todos los clientes.
6. El dueño elige un cliente y copia el texto del recordatorio que el sistema le prepara.
7. El dueño lo envía por WhatsApp o lo llama al teléfono mostrado (D13).

**Flujos alternativos:**
- **3a. No hay atrasados:** el sistema muestra «No hay clientes con atraso» y el total en la calle.
- **6a. Cliente sin teléfono:** el sistema lo indica; el dueño le recuerda en persona cuando pase por el colmado.
- **7a. El cliente abona después del recordatorio:** se ejecuta CU-F03; si queda al día, sale de la lista.
