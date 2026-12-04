(() => {
  const { API, api, formatDate, formatMoney, today } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  let registros = [];
  let mas = false;
  let peticion = 0;
  const fecha = el("fechaHistorial");
  fecha.value = fecha.max = today();

  function pintar() {
    const tipo = el("tipoHistorial").value;
    const filas = registros.filter((v) => !tipo || tipo === v.tipo);
    el("historialFilas").replaceChildren(...filas.map((v) => {
      const tr = document.createElement("tr");
      const datos = ["#" + v.id, formatDate(v.fecha, {hour: "numeric", minute: "2-digit"}),
        v.tipo === "credito" ? "Crédito" : "Contado", v.cliente || "—", formatMoney(v.total)];
      datos.forEach((dato, i) => {
        const td = tr.insertCell();
        td.textContent = dato;
        if (i === 4) td.className = "amount";
      });
      return tr;
    }));
    el("historialEstado").textContent = mas ? "Se muestran las 200 ventas más recientes de la fecha." :
      filas.length ? filas.length + " ventas" : "No hay ventas para esta selección.";
  }

  async function cargar() {
    const turno = ++peticion;
    el("historialEstado").textContent = "Cargando ventas…";
    try {
      const resultado = await api(API + "/ventas/historial?fecha=" + encodeURIComponent(fecha.value || today()));
      if (turno !== peticion) return;
      registros = resultado.data;
      mas = resultado.hay_mas;
      pintar();
    } catch (error) {
      if (turno === peticion) {
        el("historialFilas").replaceChildren();
        el("historialEstado").textContent = error.message;
      }
    }
  }

  fecha.addEventListener("change", cargar);
  el("tipoHistorial").addEventListener("change", pintar);
  cargar();
})();
