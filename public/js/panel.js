(() => {
  const { API, api, formatDate, formatMoney, today } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  el("panelFecha").textContent = formatDate(today(), { weekday: "long", day: "numeric", month: "long" });
  api(API + "/negocio/resumen").then(({ ventas, caja, cuentas, stock, semana }) => {
    el("kVentas").textContent = formatMoney(Number(ventas.contado) + Number(ventas.credito));
    el("kFacturas").textContent = ventas.cantidad + " ventas registradas";
    el("kCobrar").textContent = formatMoney(cuentas.saldo);
    el("kClientes").textContent = cuentas.clientes + " clientes con saldo";
    el("kEfectivo").textContent = formatMoney(caja.esperado);
    el("kCaja").textContent = caja.cerrada ? "Caja cerrada" : "Caja abierta";
    el("kStock").textContent = stock.alertas;
    el("resumenModos").textContent = "Hoy · Contado " + formatMoney(ventas.contado) +
      " · Crédito " + formatMoney(ventas.credito);
    const escala = Math.max(1, ...semana.map((dia) => Number(dia.total)));
    el("chart").replaceChildren(...semana.map((dia) => {
      const columna = document.createElement("div");
      columna.className = "chart-column";
      const barra = document.createElement("div");
      barra.className = "chart-bar";
      barra.style.height = (Math.max(0.03, Number(dia.total) / escala) * 8) + "rem";
      const titulo = document.createElement("span");
      titulo.textContent = formatDate(dia.fecha, { weekday: "short" });
      const detalle = formatDate(dia.fecha) + " · " + formatMoney(dia.total);
      columna.title = detalle;
      columna.setAttribute("aria-label", detalle);
      columna.append(barra, titulo);
      return columna;
    }));
    el("stockBajo").replaceChildren(...stock.productos.map((p) => {
      const fila = document.createElement("li");
      const nombre = document.createElement("strong");
      const unidades = document.createElement("small");
      nombre.textContent = p.nombre;
      unidades.textContent = p.existencia + " en stock · mínimo " + p.minimo;
      fila.append(nombre, unidades);
      return fila;
    }));
    if (!stock.alertas) {
      const fila = document.createElement("li");
      fila.textContent = "No hay productos por reponer.";
      el("stockBajo").append(fila);
    }
    el("panelEstado").textContent = "";
  }).catch((error) => { el("panelEstado").textContent = error.message; });
})();
