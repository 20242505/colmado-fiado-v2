(() => {
  const { API, api, formatDate, formatMoney } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const proveedor = el("proveedorCompra");
  const compras = el("listaCompras");
  const compraPago = el("compraPago");
  const estado = el("estadoCompras");
  const lineas = el("lineasCompra");
  let opciones = [];
  let pendientes = [];
  let pedido = 0;
  let contador = 0;
  const ruta = () => {
    if (!proveedor.value) throw new Error("Selecciona o crea un proveedor.");
    return API + "/proveedores/" + proveedor.value;
  };
  const mostrar = (mensaje, error = false) => {
    estado.textContent = mensaje;
    estado.classList.toggle("form-error", error);
  };

  function agregarLinea() {
    const linea = document.createElement("div");
    linea.className = "form-grid";
    const sufijo = ++contador;
    linea.innerHTML = '<div class="field full"><label>Producto<select name="producto" required></select></label></div>' +
      '<div class="field"><label>Cantidad<input name="cantidad" type="number" min="1" step="1" value="1" required /></label></div>' +
      '<div class="field"><label>Costo unitario<input name="costo" type="number" min=".01" step=".01" required /></label></div>' +
      '<button type="button" class="btn secondary">Quitar producto</button>';
    linea.querySelectorAll("label").forEach((label, i) => {
      const input = label.querySelector("select, input");
      input.id = "linea-" + sufijo + "-" + i;
      label.htmlFor = input.id;
    });
    const seleccion = linea.querySelector("select");
    seleccion.append(new Option("Selecciona un producto", ""), ...opciones.map((p) => new Option(p.nombre, p.id_producto)));
    seleccion.addEventListener("change", () => {
      const producto = opciones.find((p) => String(p.id_producto) === seleccion.value);
      linea.querySelector('[name="costo"]').value = producto?.precio_compra || "";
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
    const items = Array.from(lineas.children, (linea) => ({
      producto_id: Number(linea.querySelector("select").value),
      cantidad: linea.querySelector('[name="cantidad"]').valueAsNumber,
      costo_unitario: linea.querySelector('[name="costo"]').value,
    }));
    const nueva = await api(ruta() + "/compras", { method: "POST", body: {
      items, fecha_vencimiento: el("venceCompra").value || null,
    }});
    lineas.replaceChildren();
    agregarLinea();
    el("venceCompra").value = "";
    mostrar("Compra #" + nueva.id_compra + " registrada. Existencias actualizadas.");
    await cargarCompras();
  });
  enviar("nuevoPago", async () => {
    const pago = await api(ruta() + "/pagos", { method: "POST", body: {
      compra_id: Number(compraPago.value), monto: el("montoPago").value,
    }});
    mostrar("Pago de " + formatMoney(pago.monto) + " registrado.");
    await cargarCompras();
  });

  Promise.all([cargarProveedores(""), api(API + "/productos")]).then(([, catalogo]) => {
    opciones = catalogo.data;
    if (!lineas.children.length) agregarLinea();
  }).catch((error) => mostrar(error.message, true));
})();
