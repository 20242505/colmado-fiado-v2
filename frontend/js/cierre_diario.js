/* Responsable: Pedro Eusebio. Cuadre de caja del día (servicio de cierre, puerto 5003). */
(() => {
  "use strict";

  const { API, api, session, formatMoney, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const money = (value) => formatMoney(value);
  const date = el("closingDate");
  const counted = el("countedCash");
  const observations = el("observations");
  const closeButton = el("closeDayButton");
  const expenseButtons = document.querySelectorAll(
    '[data-modal-open="expenseModal"]',
  );
  const yo = session();
  const currentDate = today();
  let day = null; // lo que devuelve GET /cierres/resumen

  function renderExpenses() {
    const rows = day.gastos.map((expense) => {
      const row = el("expenseRowTemplate").content.cloneNode(true);
      row.querySelector("[data-field='description']").textContent =
        expense.descripcion;
      const type = row.querySelector("[data-field='type']");
      type.textContent = expense.tipo === "casa" ? "Casa" : "Negocio";
      type.classList.add(expense.tipo === "casa" ? "warning" : "neutral");
      row.querySelector("[data-field='time']").textContent = expense.hora;
      row.querySelector("[data-field='amount']").textContent = money(
        -expense.monto,
      );
      return row;
    });
    if (!rows.length)
      rows.push(el("emptyExpenseTemplate").content.cloneNode(true));
    el("expenseRows").replaceChildren(...rows);
  }

  function renderDifference() {
    const box = el("differenceBox");
    const closed = Boolean(day.cierre);
    const valid = counted.value !== "" && counted.checkValidity();
    closeButton.disabled = !valid || closed || yo?.rolClave !== "dueno";
    box.className = "difference-box neutral-diff";
    el("difference").textContent = "—";
    el("differenceMessage").textContent =
      "Ingresa un importe válido para comparar.";

    if (!valid) return;
    // Se compara en centavos para no arrastrar errores de decimales.
    const difference =
      (Math.round(counted.valueAsNumber * 100) -
        Math.round(day.efectivo_esperado * 100)) /
      100;
    if (difference > 0) {
      box.className = "difference-box positive-diff";
      el("differenceMessage").textContent = "Sobrante en caja";
    } else if (difference < 0) {
      box.className = "difference-box negative-diff";
      el("differenceMessage").textContent = "Faltante en caja";
    } else {
      box.className = "difference-box exact-diff";
      el("differenceMessage").textContent = "La caja está cuadrada";
    }
    el("difference").textContent = money(difference);
  }

  function render() {
    el("totalSales").textContent = money(day.ventas_contado + day.ventas_fiado);
    el("salesCount").textContent = day.cantidad_ventas;
    el("expectedCash").textContent = el("expectedCashSecond").textContent =
      money(day.efectivo_esperado);
    el("totalExpenses").textContent = el("expenseMovement").textContent = money(
      -day.total_gastos || 0,
    );
    el("expenseCount").textContent = day.gastos.length;
    el("profit").textContent = money(day.ganancia);
    el("cashSales").textContent = money(day.ventas_contado);
    el("creditSales").textContent = money(day.ventas_fiado);
    el("payments").textContent = money(day.abonos);

    const closed = Boolean(day.cierre);
    if (closed) {
      counted.value = day.cierre.efectivo_contado;
      observations.value = day.cierre.observaciones || "";
    }
    counted.readOnly = observations.readOnly = closed;
    // Los gastos solo se registran para hoy (se guardan con la hora actual).
    expenseButtons.forEach((button) => {
      button.disabled = closed || date.value !== currentDate;
    });
    el("closingStatus").className =
      `status-pill ${closed ? "success" : "warning"}`;
    el("closingStatus").textContent = closed ? "Completado" : "Pendiente";
    el("dayStatus").textContent = closed
      ? "Este día ya está cerrado"
      : "Día listo para cerrar";
    el("dayStatusText").textContent = closed
      ? "El cierre quedó guardado y no se puede cambiar."
      : yo?.rolClave === "dueno"
        ? "Confirma el efectivo contado para finalizar."
        : "Solo el dueño puede cerrar el día.";
    renderExpenses();
    renderDifference();
  }

  async function selectDay() {
    if (!date.value || !date.checkValidity()) date.value = currentDate;
    try {
      day = await api(`${API.cierre}/cierres/resumen?fecha=${date.value}`);
    } catch (error) {
      toast("No se cargó el día", error.message, "error");
      return;
    }
    counted.value = "";
    observations.value = "";
    render();
  }

  counted.addEventListener("input", () => day && renderDifference());

  el("expenseForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!day || day.cierre) return;
    const form = event.currentTarget;
    const description = el("expenseDescription").value.trim();
    if (!description) {
      toast("Falta la descripción", "Indica el motivo de la salida.", "error");
      return;
    }
    try {
      await api(`${API.cierre}/gastos`, {
        method: "POST",
        body: {
          id_usuario: yo.id_usuario,
          descripcion: description,
          tipo: el("expenseType").value,
          monto: el("expenseAmount").valueAsNumber,
        },
      });
    } catch (error) {
      toast("No se registró el gasto", error.message, "error");
      return;
    }
    form.reset();
    setModal(el("expenseModal"), false);
    await selectDay();
    toast("Gasto registrado", "Ya está incluido en el cierre de hoy.");
  });

  closeButton.addEventListener("click", async () => {
    if (!day || day.cierre || !counted.reportValidity()) return;
    try {
      day = await api(`${API.cierre}/cierres`, {
        method: "POST",
        body: {
          id_usuario: yo.id_usuario,
          fecha: date.value,
          efectivo_contado: counted.valueAsNumber,
          observaciones: observations.value.trim() || null,
        },
      });
    } catch (error) {
      toast("No se pudo cerrar", error.message, "error");
      return;
    }
    render();
    date.focus();
    toast("Cierre guardado", "El día quedó cerrado.");
  });

  el("dataMode").textContent = "Datos reales";
  date.value = date.max = currentDate;
  date.addEventListener("change", selectDay);
  selectDay();
})();
