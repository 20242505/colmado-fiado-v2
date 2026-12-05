(() => {
  const { API, api, formatMoney, session, setModal, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const carrito = [];
  let unidades = [];
  let seleccion = null;
  let turnoSeleccion = 0;
  let pesaje = null;
  let lectura = 0;
  let ultimaOperacion = null;
  let productos = [];
  let clientes = [];
  let guardando = false;
  let zonasDelivery = [];
  const delivery = () => el("modalidadVenta").value === "delivery";
  const credito = () => !delivery() && el("tipoVenta").value === "credito";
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
      (p) => p.nombre + " · " + formatMoney(p.precio_venta) + " · " + p.existencia + " " + p.unidad_base + " disponibles",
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
    const [catalogo, cuentas, medidas] = await Promise.all([
      api(API + "/productos"), api(API + "/clientes"), api(API + "/productos/unidades"),
    ]);
    unidades = medidas.data;
    productos = catalogo.data;
    clientes = cuentas;
    pintarProductos();
    pintarClientes();
  }

  function pintarModo() {
    el("clienteCredito").hidden = !(credito() || delivery());
    el("clienteVenta").required = credito() || delivery();
    el("formaVenta").hidden = delivery();
    el("datosDelivery").hidden = !delivery();
    el("datosDelivery").querySelectorAll("input,select").forEach(control=>control.disabled=!delivery());
    el("crearClienteDelivery").hidden = !delivery();
    for (const id of ["telefonoDelivery","direccionDelivery","zonaDelivery","tarifaDelivery"]) el(id).required = delivery();
    el("tarifaDelivery").readOnly = session()?.rolClave !== "dueno";
    el("confirmarVenta").textContent = delivery() ? "Crear pedido demo" : "Registrar venta";
    const cliente = clientes.find((c) => c.idCliente === Number(el("clienteVenta").value));
    el("creditoDisponible").textContent = cliente ? "Crédito disponible " + formatMoney(cliente.disponible) : "";
    el("confirmarVenta").disabled = guardando || !carrito.length || ((credito() || delivery()) && !cliente) || (delivery() && !el("zonaDelivery").value);
    el("confirmarAbono").disabled = !el("clienteAbono").value;
  }


  function enteroFijo(valor, escala) {
    const texto = String(valor).trim().replace(",", ".");
    const partes = /^([0-9]{1,12})(?:\.([0-9]{1,6}))?$/.exec(texto);
    if (!partes || (partes[2] || "").length > escala) throw new Error("Digita una cantidad válida, con hasta " + escala + " decimales.");
    const decimales = (partes[2] || "").padEnd(escala, "0");
    return BigInt(partes[1] + decimales);
  }

  function decimalFijo(unidades, escala) {
    const texto = unidades.toString().padStart(escala + 1, "0");
    return texto.slice(0, -escala) + "." + texto.slice(-escala);
  }

  function pintarCarrito() {
    let total = 0n;
    const filas = carrito.map(({producto, cotizacion}, indice) => {
      total += enteroFijo(cotizacion.subtotal, 2);
      const fila = document.createElement("li");
      const titulo = document.createElement("span");
      const nombre = document.createElement("strong");
      nombre.textContent = producto.nombre;
      const detalle = document.createElement("small");
      detalle.textContent = cotizacion.cantidad.replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "") + " " + cotizacion.unidad;
      titulo.append(nombre, detalle);
      const importe = document.createElement("span");
      importe.textContent = formatMoney(cotizacion.subtotal);
      const quitar = document.createElement("button");
      quitar.type = "button";
      quitar.className = "btn secondary";
      quitar.textContent = "Quitar";
      quitar.setAttribute("aria-label", "Quitar " + producto.nombre);
      quitar.addEventListener("click", () => {
        carrito.splice(indice, 1);
        pintarCarrito();
      });
      fila.append(titulo, importe, quitar);
      return fila;
    });
    el("carrito").replaceChildren(...filas);
    el("carritoVacio").hidden = filas.length > 0;
    el("subtotalDelivery").hidden = !delivery();
    if (delivery()) {
      let tarifa = 0n;
      try { tarifa = enteroFijo(el("tarifaDelivery").value || "0",2); } catch {}
      el("subtotalDelivery").textContent = "Mercancía " + formatMoney(decimalFijo(total,2)) + " · Delivery " + formatMoney(decimalFijo(tarifa,2));
      total += tarifa;
    }
    el("totalVenta").textContent = formatMoney(decimalFijo(total, 2));
    pintarModo();
  }

  function clavePara(operacion, cuerpo) {
    const firma = JSON.stringify([operacion, cuerpo]);
    if (ultimaOperacion?.firma !== firma) ultimaOperacion = {firma, clave: crypto.randomUUID()};
    return ultimaOperacion.clave;
  }

  function controlesDeUnidad(control, dimension, valor) {
    control.replaceChildren(...unidades.filter((u) => u.dimension === dimension).map((u) => new Option(u.nombre, u.codigo)));
    control.value = valor;
  }

  async function agregar(entrada, campos) {
    const datos = {...campos, codigo_escaneado: entrada.codigo};
    const cotizacion = await api(API + "/productos/" + entrada.producto.id_producto + "/cotizar", {method: "POST", body: datos});
    const id = entrada.producto.id_producto;
    const ya = carrito.filter(({producto}) => producto.id_producto === id)
      .reduce((suma, linea) => suma + enteroFijo(linea.cotizacion.cantidad_base, 6), 0n);
    if (ya + enteroFijo(cotizacion.cantidad_base, 6) > enteroFijo(cotizacion.existencia, 6)) {
      throw new Error("La venta supera las existencias disponibles.");
    }
    carrito.push({producto: entrada.producto, datos, cotizacion});
    pintarCarrito();
    alertar("");
    el("cantidadVenta").value = "1";
  }

  function cancelarLectura() {
    lectura++;
    BalanzaColmado.cancelar();
  }

  function mostrarPeso(entrada) {
    cancelarLectura();
    pesaje = {entrada, fuente: "manual", netoYaMedido: false};
    el("formPeso").reset();
    el("taraPeso").disabled = false;
    el("detallePeso").textContent = entrada.producto.nombre + " · " + formatMoney(entrada.producto.precio_venta)
      + " por " + entrada.producto.unidad_venta + " · " + entrada.producto.existencia + " " + entrada.producto.unidad_base + " disponibles";
    controlesDeUnidad(el("unidadPeso"), "peso", entrada.producto.unidad_venta);
    el("estadoPeso").textContent = "";
    el("netoPeso").textContent = "";
    setModal(el("modalPeso"), true);
    el("pesoGruto").focus();
  }

  async function seleccionar(producto, codigo = null, paqueteId = null, escaneado = false) {
    const turno = ++turnoSeleccion;
    seleccion = null;
    el("campoUnidad").hidden = true;
    el("campoPresentacion").hidden = true;
    el("presentacionVenta").replaceChildren();
    if (!producto) return;
    const actual = {producto, codigo};
    seleccion = actual;
    if (producto.modalidad === "peso") {
      mostrarPeso(actual);
      return;
    }
    if (producto.modalidad === "volumen") {
      controlesDeUnidad(el("unidadVenta"), "volumen", producto.unidad_venta);
      el("campoUnidad").hidden = false;
    }
    if (producto.modalidad === "presentacion" || paqueteId) {
      const {data} = await api(API + "/productos/" + producto.id_producto + "/presentaciones");
      if (turno !== turnoSeleccion) return;
      el("presentacionVenta").replaceChildren(new Option("Selecciona presentación", ""),
        ...data.map((p) => new Option(p.nombre, p.id)));
      el("presentacionVenta").value = paqueteId || "";
      el("campoPresentacion").hidden = false;
    }
    if (escaneado && (producto.modalidad === "unidad" || paqueteId)) {
      await agregar(actual, {cantidad: "1", presentacion_id: paqueteId});
      el("codigoLector").focus();
    }
  }

  async function escanear() {
    const campo = el("codigoLector");
    const codigo = campo.value.trim();
    if (!codigo) return;
    campo.value = "";
    try {
      const r = await api(API + "/productos/buscar-codigo?codigo=" + encodeURIComponent(codigo));
      el("buscarProducto").value = "";
      pintarProductos();
      el("productoVenta").value = r.producto.id_producto;
      await seleccionar(r.producto, r.codigo, r.presentacion_id, true);
    } catch (error) {
      alertar(error.message, true);
      campo.focus();
    }
  }

  function pesoConfirmable() {
    const bruto = enteroFijo(el("pesoGruto").value, 6);
    const tara = pesaje.netoYaMedido ? 0n : enteroFijo(el("taraPeso").value || "0", 6);
    if (bruto <= tara) throw new Error("El peso neto debe ser mayor que cero.");
    return decimalFijo(bruto - tara, 6);
  }

  el("activarLector").addEventListener("click", () => {
    el("panelLector").hidden = false;
    el("codigoLector").focus();
  });
  el("codigoLector").addEventListener("keydown", (evento) => {
    if (["Enter", "Tab"].includes(evento.key) && el("codigoLector").value.trim()) {
      evento.preventDefault();
      escanear();
    }
  });
  el("productoVenta").addEventListener("change", () => {
    const producto = productos.find((p) => p.id_producto === Number(el("productoVenta").value));
    seleccionar(producto).catch((error) => alertar(error.message, true));
  });
  el("pesarProducto").addEventListener("click", () => {
    if (!seleccion) return alertar("Selecciona o escanea un producto para pesarlo.", true);
    if (seleccion.producto.modalidad !== "peso") return alertar("Este producto se vende por cantidad o presentación.", true);
    mostrarPeso(seleccion);
  });
  el("digitarPeso").addEventListener("click", () => {
    cancelarLectura();
    pesaje.fuente = "manual";
    pesaje.netoYaMedido = false;
    el("taraPeso").disabled = false;
    el("estadoPeso").textContent = "";
    el("pesoGruto").focus();
  });
  el("conectarBalanza").addEventListener("click", async () => {
    try {
      await BalanzaColmado.conectar();
      el("estadoPeso").textContent = "Balanza serial conectada.";
    } catch (error) {
      el("estadoPeso").textContent = error.message + " Puedes digitar el peso.";
    }
  });
  el("leerPeso").addEventListener("click", async () => {
    const intento = ++lectura;
    const activo = pesaje;
    const boton = el("leerPeso");
    boton.disabled = true;
    try {
      const resultado = await BalanzaColmado.leer();
      if (lectura !== intento || activo !== pesaje || el("modalPeso").getAttribute("aria-hidden") === "true") return;
      pesaje.fuente = "electronico";
      pesaje.netoYaMedido = true;
      el("pesoGruto").value = resultado.peso;
      el("unidadPeso").value = resultado.unidad;
      el("taraPeso").value = "0";
      el("taraPeso").disabled = true;
      el("netoPeso").textContent = "Neto " + resultado.peso + " " + resultado.unidad;
      el("estadoPeso").textContent = "Peso estable leído. Confirma para agregar.";
    } catch {
      if (lectura === intento) {
        el("estadoPeso").textContent = "No se pudo leer la balanza. Puedes pesarlo en otra balanza y digitar el peso aquí.";
        el("pesoGruto").focus();
      }
    } finally {
      boton.disabled = false;
    }
  });
  for (const id of ["pesoGruto", "taraPeso", "unidadPeso"]) {
    el(id).addEventListener("input", () => {
      cancelarLectura();
      pesaje.fuente = "manual";
      pesaje.netoYaMedido = false;
      el("taraPeso").disabled = false;
      try { el("netoPeso").textContent = "Neto " + pesoConfirmable() + " " + el("unidadPeso").value; }
      catch { el("netoPeso").textContent = ""; }
    });
  }
  new MutationObserver(() => {
    if (el("modalPeso").getAttribute("aria-hidden") === "true") cancelarLectura();
  }).observe(el("modalPeso"), {attributes: true, attributeFilter: ["aria-hidden"]});
  el("formPeso").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    cancelarLectura();
    const boton = el("confirmarPeso");
    boton.disabled = true;
    try {
      const neto = pesoConfirmable();
      const reportado = pesaje.netoYaMedido;
      const bruto = reportado ? null : decimalFijo(enteroFijo(el("pesoGruto").value, 6), 6);
      const tara = reportado ? "0" : decimalFijo(enteroFijo(el("taraPeso").value || "0", 6), 6);
      await agregar(pesaje.entrada, {cantidad: neto, pesaje: {
        neto, bruto, tara, unidad: el("unidadPeso").value, fuente: pesaje.fuente, neto_reportado: reportado,
      }});
      setModal(el("modalPeso"), false);
      if (!el("panelLector").hidden) el("codigoLector").focus();
    } catch (error) {
      el("estadoPeso").textContent = error.message;
    } finally {
      boton.disabled = false;
    }
  });

  async function registrar(autorizacion = {}) {
    if (!carrito.length) throw new Error("Agrega un producto.");
    const nota = el("notaVenta").value.trim() || null;
    if (delivery()) {
      const body = {cliente_id:Number(el("clienteVenta").value), zona_id:Number(el("zonaDelivery").value),
        telefono:el("telefonoDelivery").value.trim(), direccion:el("direccionDelivery").value.trim(),
        referencia:el("referenciaDelivery").value.trim() || null, notas:nota, pago:el("pagoDelivery").value,
        items:carrito.map(({producto,datos})=>({producto_id:producto.id_producto,...datos}))};
      if (session()?.rolClave === "dueno") body.tarifa=el("tarifaDelivery").value;
      const resultado=await api(API+"/delivery/pedidos",{method:"POST",body,headers:{"Idempotency-Key":clavePara("delivery",body)}});
      ultimaOperacion=null; carrito.length=0; el("notaVenta").value=""; pintarCarrito();
      alertar("Pedido DEL-"+resultado.id+" creado por "+formatMoney(resultado.total)+". No contabilizado. Consulta la cola Delivery.");
      return;
    }
    const esCredito = credito();
    const ruta = esCredito ? "/ventas/credito" : "/ventas/contado";
    const body = esCredito
      ? { idCliente: Number(el("clienteVenta").value), nota,
          productos: carrito.map(({ producto, datos }) => ({ idProducto: producto.id_producto, ...datos })) }
      : { observacion: nota,
          items: carrito.map(({ producto, datos }) => ({ producto_id: producto.id_producto, ...datos })) };
    const clave = clavePara(ruta, {...body, aprobacion: Boolean(Object.keys(autorizacion).length)});
    const resultado = await api(API + ruta, {
      method: "POST", headers: {"Idempotency-Key": clave}, body: {...body, ...autorizacion},
    });
    ultimaOperacion = null;
    carrito.length = 0;
    el("notaVenta").value = "";
    pintarCarrito();
    const numero = resultado.idVenta ?? resultado.id_venta;
    alertar("Venta #" + numero + " registrada por " + formatMoney(resultado.total) +
      (resultado.aviso ? ". " + resultado.aviso : "."));
    cargar().catch((error) => toast("Venta guardada", error.message, "error"));
  }

  el("buscarProducto").addEventListener("input", pintarProductos);
  el("tipoVenta").addEventListener("change", pintarModo);
  async function cargarZonasDelivery() {
    const r=await api(API+"/delivery/zonas");
    zonasDelivery=r.data.filter(z=>z.activo);
    llenarSelect("zonaDelivery",zonasDelivery,z=>z.nombre+" · "+formatMoney(z.tarifa),"Selecciona zona");
    el("tarifaDelivery").value=zonasDelivery.find(z=>z.id===Number(el("zonaDelivery").value))?.tarifa ?? "";
  }
  el("modalidadVenta").addEventListener("change", async ()=>{
    pintarCarrito();
    if(delivery()) try {await cargarZonasDelivery(); pintarCarrito();} catch(e){alertar(e.message,true);}
    else {el("buscarClienteDelivery").value=""; pintarClientes();}
  });
  el("zonaDelivery").addEventListener("change",()=>{
    el("tarifaDelivery").value=zonasDelivery.find(z=>z.id===Number(el("zonaDelivery").value))?.tarifa ?? "";
    pintarCarrito();
  });
  el("tarifaDelivery").addEventListener("input",pintarCarrito);
  el("buscarClienteDelivery").addEventListener("input",()=>{
    const q=buscar(el("buscarClienteDelivery").value);
    llenarSelect("clienteVenta",clientes.filter(c=>c.activo && buscar(c.nombre+" "+(c.telefono||"")).includes(q)).map(c=>({id:c.idCliente,...c})),c=>c.nombre,"Selecciona cliente");
    pintarModo();
  });
  el("clienteVenta").addEventListener("change",()=>{
    if(!delivery()) return;
    const c=clientes.find(c=>c.idCliente===Number(el("clienteVenta").value));
    el("telefonoDelivery").value=c?.telefono||""; el("direccionDelivery").value=c?.direccion||"";
  });
  el("crearClienteDelivery").addEventListener("click",async()=>{
    const nombre=prompt("Nombre del nuevo cliente"); if(!nombre?.trim())return;
    try {const c=await api(API+"/clientes",{method:"POST",body:{nombre:nombre.trim()}});
      await cargar(); el("clienteVenta").value=c.idCliente; pintarModo(); }
    catch(e){alertar(e.message,true);}
  });
  el("clienteVenta").addEventListener("change", pintarModo);
  el("clienteAbono").addEventListener("change", pintarModo);
  el("agregarProducto").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (!seleccion) return alertar("Selecciona un producto.", true);
    if (seleccion.producto.modalidad === "peso") return mostrarPeso(seleccion);
    const boton = evento.submitter;
    boton.disabled = true;
    try {
      const cantidad = decimalFijo(enteroFijo(el("cantidadVenta").value, 6), 6);
      await agregar(seleccion, { cantidad,
        unidad: el("campoUnidad").hidden ? null : el("unidadVenta").value,
        presentacion_id: Number(el("presentacionVenta").value) || null,
      });
    } catch (error) {
      alertar(error.message, true);
    } finally {
      boton.disabled = false;
    }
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
      const body = { idCliente: Number(el("clienteAbono").value), monto: el("montoAbono").value };
      const pago = await api(API + "/abonos", { method: "POST", body, headers: {"Idempotency-Key": clavePara("abono", body)} });
      ultimaOperacion = null;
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
