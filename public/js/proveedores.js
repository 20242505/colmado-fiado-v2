(() => {
  const { API, api, formatDate, formatMoney } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const proveedor = el("proveedorCompra");
  const compras = el("listaCompras");
  const compraPago = el("compraPago");
  const estado = el("estadoCompras");
  const lineas = el("lineasCompra");
  let opciones = [];
  let unidades = [];
  let pendientes = [];
  let pedido = 0;
  let contador = 0;
  const reintentos = new Map();
  const ruta = () => {
    if (!proveedor.value) throw new Error("Selecciona o crea un proveedor.");
    return API + "/proveedores/" + proveedor.value;
  };
  const mostrar = (mensaje, error = false) => {
    estado.textContent = mensaje;
    estado.classList.toggle("form-error", error);
  };

  async function registrar(path, body) {
    const destino = ruta() + path;
    const firma = JSON.stringify([destino, body]);
    if (reintentos.get(path)?.firma !== firma) reintentos.set(path, {firma, clave: crypto.randomUUID()});
    const resultado = await api(destino, {method: "POST", body, headers: {"Idempotency-Key": reintentos.get(path).clave}});
    reintentos.delete(path);
    return resultado;
  }

  function agregarLinea() {
    const linea = document.createElement("div");
    linea.className = "form-grid";
    const sufijo = ++contador;
    linea.innerHTML = '<div class="field full"><label>Producto<select name="producto" required></select></label></div>' +
      '<div class="field"><label>Cantidad<input name="cantidad" type="number" min=".000001" step=".000001" value="1" required /></label></div>' +
      '<div class="field"><label>Unidad o presentación<select name="medida" required></select></label></div>' +
      '<div class="field"><label>Costo por unidad elegida<input name="costo" type="number" min=".000001" step=".000001" required /></label></div>' +
      '<button type="button" class="btn secondary">Quitar producto</button>';
    linea.querySelectorAll("label").forEach((label, i) => {
      const input = label.querySelector("select, input");
      input.id = "linea-" + sufijo + "-" + i;
      label.htmlFor = input.id;
    });
    const seleccion = linea.querySelector("select");
    seleccion.append(new Option("Selecciona un producto", ""), ...opciones.map((p) => new Option(p.nombre, p.id_producto)));
    const medida = linea.querySelector('[name="medida"]');
    const cantidad = linea.querySelector('[name="cantidad"]');
    const costo = linea.querySelector('[name="costo"]');
    let actual = null;
    let turno = 0;
    medida.addEventListener("change", () => {
      costo.value = medida.value === actual?.unidad_base && Number(actual.precio_compra_exacto) > 0 ?
        actual.precio_compra_exacto : "";
      const entero = actual?.modalidad === "unidad" || medida.value.startsWith("p:");
      cantidad.step = entero ? "1" : ".000001";
      cantidad.min = cantidad.step;
    });
    seleccion.addEventListener("change", async () => {
      const seleccionada = ++turno;
      actual = opciones.find((p) => String(p.id_producto) === seleccion.value);
      medida.replaceChildren();
      costo.value = "";
      if (!actual) return;
      const base = unidades.find((u) => u.codigo === actual.unidad_base);
      const compatibles = unidades.filter((u) => u.dimension === base?.dimension);
      medida.replaceChildren(...compatibles.map((u) => new Option(u.nombre, u.codigo)));
      medida.value = actual.unidad_base;
      medida.dispatchEvent(new Event("change"));
      try {
        const {data} = await api(API + "/productos/" + actual.id_producto + "/presentaciones");
        if (seleccionada === turno) medida.append(...data.map((p) => new Option(p.nombre, "p:" + p.id)));
      } catch (error) {
        if (seleccionada === turno) mostrar(error.message, true);
      }
    });
    linea.querySelector("button").addEventListener("click", () => {
      if (lineas.children.length > 1) linea.remove();
    });
    lineas.append(linea);
  }

  async function cargarCompras() {
    const actual = ++pedido;
    const data = proveedor.value ? (await api(ruta() + "/compras")).data : [];
    if (actual !== pedido) return;
    compras.replaceChildren(...data.map((compra) => {
      const fila = document.createElement("tr");
      const valores = ["#" + compra.id_compra, compra.fecha_vencimiento ? formatDate(compra.fecha_vencimiento) : "—",
        formatMoney(compra.total), formatMoney(compra.saldo_pendiente)];
      valores.forEach((valor, i) => {
        const td = fila.insertCell();
        td.textContent = valor;
        if (i > 1) td.className = "amount";
      });
      return fila;
    }));
    if (!data.length) {
      const fila = compras.insertRow();
      const celda = fila.insertCell();
      celda.colSpan = 4;
      celda.textContent = "Sin compras registradas.";
    }
    pendientes = data.filter((c) => c.saldo_pendiente > 0);
    compraPago.replaceChildren(new Option("Selecciona una compra", ""), ...pendientes.map((c) =>
      new Option("#" + c.id_compra + " · " + formatMoney(c.saldo_pendiente), c.id_compra)));
    el("montoPago").value = "";
    el("montoPago").removeAttribute("max");
    el("nuevoPago").querySelector("button").disabled = !pendientes.length;
  }

  async function cargarProveedores(seleccion) {
    const { data } = await api(API + "/proveedores");
    proveedor.replaceChildren(new Option("Selecciona un proveedor", ""), ...data.map((p) => new Option(p.nombre, p.id_proveedor)));
    proveedor.value = seleccion || "";
    await cargarCompras();
  }

  function enviar(id, accion) {
    el(id).addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = evento.submitter;
      boton.disabled = true;
      try {
        await accion();
      } catch (error) {
        mostrar(error.message, true);
      } finally {
        boton.disabled = id === "nuevoPago" && !pendientes.length;
      }
    });
  }

  proveedor.addEventListener("change", () => cargarCompras().catch((error) => mostrar(error.message, true)));
  compraPago.addEventListener("change", () => {
    const compra = pendientes.find((c) => String(c.id_compra) === compraPago.value);
    if (compra) {
      el("montoPago").max = compra.saldo_pendiente;
      el("montoPago").value = compra.saldo_pendiente;
    }
  });
  el("agregarLinea").addEventListener("click", agregarLinea);
  enviar("nuevoProveedor", async () => {
    const nuevo = await api(API + "/proveedores", { method: "POST", body: {
      nombre: el("nombreProveedor").value.trim(), telefono: el("telefonoProveedor").value.trim() || null,
    }});
    el("nuevoProveedor").reset();
    await cargarProveedores(nuevo.id_proveedor);
    mostrar("Proveedor registrado.");
  });
  enviar("nuevaCompra", async () => {
    const items = Array.from(lineas.children, (linea) => {
      const medida = linea.querySelector('[name="medida"]').value;
      const presentacion = medida.startsWith("p:");
      return {
        producto_id: Number(linea.querySelector('[name="producto"]').value),
        cantidad: linea.querySelector('[name="cantidad"]').value,
        costo_unitario: linea.querySelector('[name="costo"]').value,
        unidad: presentacion ? null : medida,
        presentacion_id: presentacion ? Number(medida.slice(2)) : null,
      };
    });
    const nueva = await registrar("/compras", {items, fecha_vencimiento: el("venceCompra").value || null});
    lineas.replaceChildren();
    agregarLinea();
    el("venceCompra").value = "";
    mostrar("Compra #" + nueva.id_compra + " registrada. Existencias actualizadas.");
    await cargarCompras();
  });
  enviar("nuevoPago", async () => {
    const pago = await registrar("/pagos", {
      compra_id: Number(compraPago.value), monto: el("montoPago").value,
    });
    mostrar("Pago de " + formatMoney(pago.monto) + " registrado.");
    await cargarCompras();
  });

  Promise.all([cargarProveedores(""), api(API + "/productos"), api(API + "/productos/unidades")]).then(([, catalogo, medidas]) => {
    opciones = catalogo.data;
    unidades = medidas.data;
    if (!lineas.children.length) agregarLinea();
  }).catch((error) => mostrar(error.message, true));
})();
