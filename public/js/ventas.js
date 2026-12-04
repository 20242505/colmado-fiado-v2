(() => {
  const { API, api, formatMoney, session, setModal, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const carrito = new Map();
  let productos = [];
  let clientes = [];
  let guardando = false;
  const credito = () => el("tipoVenta").value === "credito";
  const buscar = (texto) => String(texto).normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

  const alertar = (mensaje, error = false) => {
    el("estadoCaja").textContent = mensaje;
    el("estadoCaja").classList.toggle("form-error", error);
  };

  function llenarSelect(id, items, etiqueta, placeholder, deshabilitado = () => false) {
    const control = el(id);
    const previo = control.value;
    const opciones = items.map(({ id, ...item }) => {
      const option = new Option(etiqueta(item), id);
      option.disabled = deshabilitado(item);
      return option;
    });
    control.replaceChildren(new Option(placeholder, ""), ...opciones);
    if (opciones.some(({value, disabled}) => value === previo && !disabled)) control.value = previo;
  }

  function pintarProductos() {
    const termino = buscar(el("buscarProducto").value.trim());
    const encontrados = productos.filter((p) => buscar(p.nombre + " " + p.codigo).includes(termino));
    llenarSelect("productoVenta", encontrados.map((p) => ({ id: p.id_producto, ...p })),
      (p) => p.nombre + " · " + formatMoney(p.precio_venta) + " · " + p.existencia + " disponibles",
      "Selecciona un producto", (p) => p.existencia === 0);
  }

  function pintarClientes() {
    llenarSelect("clienteVenta", clientes.filter((c) => c.activo).map((c) => ({id: c.idCliente, ...c})),
      (c) => c.nombre, "Selecciona un cliente");
    llenarSelect("clienteAbono", clientes.filter((c) => c.saldo > 0).map((c) => ({id: c.idCliente, ...c})),
      (c) => c.nombre + " · " + formatMoney(c.saldo), "Selecciona un cliente");
    pintarModo();
  }

  async function cargar() {
    const [catalogo, cuentas] = await Promise.all([api(API + "/productos"), api(API + "/clientes")]);
    productos = catalogo.data;
    clientes = cuentas;
    pintarProductos();
    pintarClientes();
  }

  function pintarModo() {
    el("clienteCredito").hidden = !credito();
    el("clienteVenta").required = credito();
    const cliente = clientes.find((c) => c.idCliente === Number(el("clienteVenta").value));
    el("creditoDisponible").textContent = cliente ? "Crédito disponible " + formatMoney(cliente.disponible) : "";
    el("confirmarVenta").disabled = guardando || !carrito.size || (credito() && !cliente);
    el("confirmarAbono").disabled = !el("clienteAbono").value;
  }

  function pintarCarrito() {
    let total = 0;
    const filas = [...carrito.values()].map(({producto, cantidad}) => {
      const subtotal = producto.precio_venta * cantidad;
      total += subtotal;
      const fila = document.createElement("li");
      const titulo = document.createElement("span");
      const nombre = document.createElement("strong");
      nombre.textContent = producto.nombre;
      const detalle = document.createElement("small");
      detalle.textContent = cantidad + " × " + formatMoney(producto.precio_venta);
      titulo.append(nombre, detalle);
      const importe = document.createElement("span");
      importe.textContent = formatMoney(subtotal);
      const quitar = document.createElement("button");
      quitar.type = "button";
      quitar.className = "btn secondary";
      quitar.textContent = "Quitar";
      quitar.setAttribute("aria-label", "Quitar " + producto.nombre);
      quitar.addEventListener("click", () => {
        carrito.delete(producto.id_producto);
        pintarCarrito();
      });
      fila.append(titulo, importe, quitar);
      return fila;
    });
    el("carrito").replaceChildren(...filas);
    el("carritoVacio").hidden = filas.length > 0;
    el("totalVenta").textContent = formatMoney(total);
    pintarModo();
  }

  async function registrar(autorizacion = {}) {
    if (!carrito.size) throw new Error("Agrega un producto.");
    const lineas = [...carrito.values()];
    const nota = el("notaVenta").value.trim() || null;
    const esCredito = credito();
    const resultado = await api(API + (esCredito ? "/ventas/credito" : "/ventas/contado"), {
      method: "POST",
      body: esCredito
        ? { idCliente: Number(el("clienteVenta").value), nota, ...autorizacion,
            productos: lineas.map(({ producto, cantidad }) => ({ idProducto: producto.id_producto, cantidad })) }
        : { observacion: nota,
            items: lineas.map(({ producto, cantidad }) => ({ producto_id: producto.id_producto, cantidad })) },
    });
    carrito.clear();
    el("notaVenta").value = "";
    pintarCarrito();
    const numero = resultado.idVenta ?? resultado.id_venta;
    alertar("Venta #" + numero + " registrada por " + formatMoney(resultado.total) +
      (resultado.aviso ? ". " + resultado.aviso : "."));
    cargar().catch((error) => toast("Venta guardada", error.message, "error"));
  }

  el("buscarProducto").addEventListener("input", pintarProductos);
  el("tipoVenta").addEventListener("change", pintarModo);
  el("clienteVenta").addEventListener("change", pintarModo);
  el("clienteAbono").addEventListener("change", pintarModo);
  el("agregarProducto").addEventListener("submit", (evento) => {
    evento.preventDefault();
    const p = productos.find(({id_producto}) => id_producto === Number(el("productoVenta").value));
    if (!p) return;
    const cantidad = (carrito.get(p.id_producto)?.cantidad || 0) + el("cantidadVenta").valueAsNumber;
    if (cantidad > p.existencia) return alertar("La cantidad supera la existencia disponible.", true);
    carrito.set(p.id_producto, { producto: p, cantidad });
    el("cantidadVenta").value = 1;
    alertar("");
    pintarCarrito();
  });
  el("formVenta").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    guardando = true;
    pintarModo();
    try {
      await registrar();
    } catch (error) {
      alertar(error.message, true);
      if (error.codigo === "LIMITE_EXCEDIDO") {
        if (session()?.rolClave === "dueno") {
          if (window.confirm("¿Autorizas esta venta por encima del límite?")) {
            try { await registrar({ autorizarComoDueno: true }); }
            catch (fallo) { alertar(fallo.message, true); }
          }
        } else {
          el("authForm").reset();
          el("authError").textContent = "";
          setModal(el("authModal"), true);
        }
      }
      if (error.codigo === "SIN_EXISTENCIA") cargar().catch(() => {});
    } finally {
      guardando = false;
      pintarModo();
    }
  });
  el("authForm").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const boton = evento.submitter;
    boton.disabled = true;
    try {
      await registrar({ autorizacion: { nombre_usuario: el("authUser").value.trim(), clave: el("authPass").value } });
      setModal(el("authModal"), false);
    } catch (error) {
      el("authError").textContent = error.message;
    } finally {
      el("authPass").value = "";
      boton.disabled = false;
    }
  });
  el("formAbono").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    el("confirmarAbono").disabled = true;
    try {
      const pago = await api(API + "/abonos", {
        method: "POST",
        body: { idCliente: Number(el("clienteAbono").value), monto: el("montoAbono").value },
      });
      el("montoAbono").value = "";
      alertar("Abono registrado. Saldo pendiente " + formatMoney(pago.saldoNuevo) + ".");
      await cargar();
    } catch (error) {
      alertar(error.message, true);
    } finally {
      pintarModo();
    }
  });
  pintarModo();
  cargar().catch((error) => alertar(error.message, true));
})();
