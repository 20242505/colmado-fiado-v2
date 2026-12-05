(() => {
  "use strict";

  const {API, api, setModal} = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const ruta = API + "/finanzas";
  const estados = {ingreso: "Ingreso", egreso: "Gasto", transferencia: "Transferencia",
    aporte: "Aporte", retiro: "Retiro", desembolso: "Préstamo recibido", pago_deuda: "Abono a principal",
    apertura: "Apertura", reversion: "Reversión"};
  const tipos = {caja: "Efectivo", banco: "Banco", billetera: "Billetera", tarjeta: "Tarjeta de crédito", prestamo: "Préstamo"};
  const clases = {activo: "Activo", pasivo: "Pasivo", patrimonio: "Patrimonio", ingreso: "Ingreso", costo: "Costo", gasto: "Gasto"};
  const liquidas = ["caja", "banco", "billetera"];
  const deudas = ["tarjeta", "prestamo"];
  const equivalencias = {
    ingreso: ["Cuenta que recibe", "Categoría de ingreso", liquidas, ["ingreso"]],
    egreso: ["Categoría de gasto", "Cuenta que paga", ["gasto", "costo"], liquidas],
    transferencia: ["Cuenta de destino", "Cuenta de origen", liquidas, liquidas],
    aporte: ["Cuenta que recibe", "Patrimonio", liquidas, ["patrimonio"]],
    retiro: ["Patrimonio", "Cuenta que paga", ["patrimonio"], liquidas],
    desembolso: ["Cuenta que recibe", "Cuenta de deuda", liquidas, deudas],
    pago_deuda: ["Cuenta de deuda", "Cuenta que paga", deudas, liquidas],
  };
  const intentos = new WeakMap();
  const numeros = new Intl.NumberFormat("en-US");
  let cuentas = [];
  let cursor = null;
  let listado = [];
  let turno = 0;
  let objetivoReversion = null;

  function monto(valor) {
    const [entero, fraccion = "00"] = String(valor).split(".");
    return (entero.startsWith("-") ? "−" : "") + "RD$ " +
      numeros.format(BigInt(entero.replace("-", ""))) + "." + fraccion.padEnd(2, "0");
  }

  function opciones(control, datos, titulo) {
    const elegido = control.value;
    control.replaceChildren(new Option(titulo, ""), ...datos.map(([id, texto]) => new Option(texto, id)));
    if (datos.some(([id]) => String(id) === elegido)) control.value = elegido;
  }

  function opcionesCuenta(control, filtro, titulo = "Seleccionar cuenta") {
    opciones(control, cuentas.filter(filtro).map((c) => [c.id, c.codigo + " · " + c.nombre]), titulo);
  }

  function fila(valores) {
    const tr = document.createElement("tr");
    for (const valor of valores) {
      const td = document.createElement("td");
      if (valor instanceof Node) td.append(valor);
      else td.textContent = valor;
      tr.append(td);
    }
    return tr;
  }

  function actualizarTipos() {
    const clase = el("claseFin").value;
    const visibles = clase === "activo" ? liquidas : clase === "pasivo" ? deudas : [];
    opciones(el("tipoCuentaFin"), visibles.map((tipo) => [tipo, tipos[tipo]]), "Sin medio financiero");
    el("campoLimiteFin").hidden = el("tipoCuentaFin").value !== "tarjeta";
  }

  function actualizarMovimiento() {
    if (!equivalencias[el("tipoMovimientoFin").value]) el("tipoMovimientoFin").value = "ingreso";
    const [debito, credito, tiposDebito, tiposCredito] = equivalencias[el("tipoMovimientoFin").value];
    const paraTipos = (tiposValidos) => (c) => c.activa && tiposValidos.includes(c.tipo_financiero || c.clase);
    el("etiquetaDebito").textContent = debito;
    el("etiquetaCredito").textContent = credito;
    opcionesCuenta(el("debitoFin"), paraTipos(tiposDebito));
    opcionesCuenta(el("creditoFin"), paraTipos(tiposCredito));
  }

  function actualizarPartidas() {
    for (const control of el("partidasApertura").querySelectorAll("[data-cuenta]")) {
      opcionesCuenta(control, (c) => c.activa && ["activo", "pasivo", "patrimonio"].includes(c.clase));
    }
  }

  function nuevaPartida() {
    const contenedor = el("partidasApertura");
    if (contenedor.children.length >= 200) return;
    const grupo = document.createElement("div");
    grupo.className = "form-grid";
    const cuenta = Object.assign(document.createElement("select"), {required: true});
    cuenta.dataset.cuenta = "";
    const lado = document.createElement("select");
    lado.add(new Option("Débito", "debe"));
    lado.add(new Option("Crédito", "haber"));
    const importe = Object.assign(document.createElement("input"), {type: "number", min: ".01", step: ".01", required: true});
    for (const [nombre, control] of [["Cuenta", cuenta], ["Lado", lado], ["Importe", importe]]) {
      const campo = document.createElement("label");
      campo.className = "field";
      campo.append(nombre, control);
      grupo.append(campo);
    }
    const quitar = Object.assign(document.createElement("button"), {type: "button", className: "btn secondary", textContent: "Quitar partida"});
    quitar.addEventListener("click", () => { if (contenedor.children.length > 2) grupo.remove(); });
    grupo.append(quitar);
    contenedor.append(grupo);
    opcionesCuenta(cuenta, (c) => c.activa && ["activo", "pasivo", "patrimonio"].includes(c.clase));
  }

  function dibujarDiario() {
    const nombres = new Map(cuentas.map((c) => [c.id, c.nombre]));
    const revertidos = new Set(listado.map((m) => m.reversion_de).filter(Boolean));
    el("diarioVacio").hidden = listado.length > 0;
    el("movimientosFin").replaceChildren(...listado.map((m) => {
      const partidas = document.createElement("ul");
      for (const p of m.partidas) {
        const item = document.createElement("li");
        const esDebito = p.debe !== "0.00";
        item.textContent = (nombres.get(p.cuenta_id) || "Cuenta " + p.cuenta_id) + " · " +
          (esDebito ? "Débito " + monto(p.debe) : "Crédito " + monto(p.haber));
        partidas.append(item);
      }
      let accion = revertidos.has(m.id) ? "Revertido" : "—";
      if (!revertidos.has(m.id) && !["apertura", "reversion"].includes(m.tipo)) {
        accion = Object.assign(document.createElement("button"),
          {type: "button", className: "btn secondary", textContent: "Revertir"});
        accion.addEventListener("click", () => {
          objetivoReversion = m;
          el("detalleReversion").textContent = m.descripcion + " · asiento " + m.id;
          setModal(el("modalReversion"), true);
        });
      }
      return fila([m.fecha, estados[m.tipo] + " · " + m.descripcion, partidas, accion]);
    }));
    el("masMovimientos").hidden = cursor === null;
  }

  async function cargarDiario(mas = false) {
    const id = ++turno;
    const filtros = new URLSearchParams();
    if (el("corteFin").value) filtros.set("hasta", el("corteFin").value);
    if (el("cuentaFiltroFin").value) filtros.set("cuenta_id", el("cuentaFiltroFin").value);
    if (el("tipoFiltroFin").value) filtros.set("tipo", el("tipoFiltroFin").value);
    if (mas && cursor) filtros.set("anterior", cursor);
    const datos = await api(ruta + "/movimientos?" + filtros);
    if (id !== turno) return;
    listado = mas ? listado.concat(datos.data) : datos.data;
    cursor = datos.siguiente;
    dibujarDiario();
  }

  async function cargar() {
    const corte = el("corteFin");
    const pedido = corte.value;
    const resumen = await api(ruta + "/resumen" + (pedido ? "?corte=" + pedido : ""));
    if (pedido !== corte.value) return;
    cuentas = resumen.cuentas;
    if (!pedido) corte.value = resumen.fecha;
    el("liquidezFin").textContent = monto(resumen.liquidez);
    el("deudaFin").textContent = monto(resumen.obligaciones_financieras);
    el("aperturaFin").textContent = resumen.apertura ? "Diario abierto el " + resumen.apertura.fecha :
      "Crea las cuentas del negocio y registra la apertura antes de agregar movimientos.";
    el("abrirCorte").disabled = !!resumen.apertura || cuentas.length < 2;
    el("nuevoMovimiento").disabled = !resumen.apertura;
    el("cuentasFin").replaceChildren(...cuentas.map((c) => fila([c.codigo + " · " + c.nombre,
      tipos[c.tipo_financiero] || clases[c.clase], monto(c.saldo_inicial), monto(c.saldo),
      c.credito_disponible === null ? "—" : monto(c.credito_disponible)])));
    opcionesCuenta(el("cuentaFiltroFin"), () => true, "Todas las cuentas");
    for (const campo of ["fechaCuentaFin", "fechaMovimientoFin", "fechaAperturaFin", "fechaReversion"]) {
      if (!el(campo).value) el(campo).value = resumen.fecha;
    }
    actualizarPartidas();
    actualizarMovimiento();
    await cargarDiario();
  }

  function asistirFormulario(nombre, construir) {
    const form = el(nombre);
    form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = evento.submitter;
      const estado = form.querySelector("[data-form-status]");
      boton.disabled = true;
      estado.textContent = "";
      try {
        const [recurso, datos] = construir(Object.fromEntries(new FormData(form)));
        const firma = JSON.stringify([recurso, datos]);
        if (intentos.get(form)?.firma !== firma) intentos.set(form, {firma, clave: crypto.randomUUID()});
        await api(ruta + recurso, {method: "POST", headers: {"Idempotency-Key": intentos.get(form).clave}, body: datos});
        intentos.delete(form);
        form.reset();
        actualizarTipos();
        setModal(form.closest(".modal"), false);
        el("estadoFin").textContent = "Registro guardado.";
        await cargar().catch(mostrarError);
      } catch (error) {
        estado.textContent = error.message;
      } finally {
        boton.disabled = false;
      }
    });
  }

  function mostrarError(error) {
    el("estadoFin").textContent = error.message;
  }

  opciones(el("tipoFiltroFin"), Object.entries(estados), "Todos los movimientos");
  opciones(el("tipoMovimientoFin"), Object.keys(equivalencias).map((tipo) => [tipo, estados[tipo]]), "Seleccionar movimiento");
  el("tipoMovimientoFin").options[0].disabled = true;
  el("tipoMovimientoFin").value = "ingreso";
  el("tipoMovimientoFin").addEventListener("change", actualizarMovimiento);
  el("claseFin").addEventListener("change", actualizarTipos);
  el("tipoCuentaFin").addEventListener("change", actualizarTipos);
  el("corteFin").addEventListener("change", () => cargar().catch(mostrarError));
  for (const filtro of ["cuentaFiltroFin", "tipoFiltroFin"]) el(filtro).addEventListener("change", () => cargarDiario().catch(mostrarError));
  el("masMovimientos").addEventListener("click", () => cargarDiario(true).catch(mostrarError));
  el("agregarPartida").addEventListener("click", nuevaPartida);
  nuevaPartida();
  nuevaPartida();
  actualizarTipos();

  asistirFormulario("formCuenta", (datos) => ["/cuentas", {...datos, tipo_financiero: datos.tipo_financiero || null,
    limite_credito: datos.tipo_financiero === "tarjeta" && datos.limite_credito ? datos.limite_credito : null}]);
  asistirFormulario("formApertura", (datos) => ["/apertura", {...datos,
    partidas: [...el("partidasApertura").children].map((grupo) => {
      const [cuenta, lado, importe] = grupo.querySelectorAll("select, input");
      return {cuenta_id: Number(cuenta.value), [lado.value]: importe.value};
    })}]);
  asistirFormulario("formMovimiento", (datos) => ["/movimientos", {...datos,
    referencia: datos.referencia?.trim() || null, debito_id: Number(el("debitoFin").value),
    credito_id: Number(el("creditoFin").value)}]);
  asistirFormulario("formReversion", (datos) => ["/movimientos/" + objetivoReversion.id + "/revertir", datos]);

  cargar().catch(mostrarError);
})();
