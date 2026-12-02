/* Responsable: Pedro Eusebio. Cuadre de caja de demostración. */
(() => {
  "use strict";

  const { formatMoney, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const money = (cents) => formatMoney(cents / 100);
  const date = el("closingDate");
  const counted = el("countedCash");
  const observations = el("observations");
  const closeButton = el("closeDayButton");
  const expenseButtons = document.querySelectorAll(
    '[data-modal-open="expenseModal"]',
  );
  const currentDate = today();
  const days = new Map([
    [
      currentDate,
      {
        cashSales: 1845000,
        creditSales: 427500,
        payments: 310000,
        merchandiseCost: 1268000,
        salesCount: 47,
        expenses: [
          {
            description: "Compra de hielo",
            type: "negocio",
            amount: 65000,
            time: "10:35 a. m.",
          },
          {
            description: "Transporte de mercancía",
            type: "negocio",
            amount: 90000,
            time: "1:20 p. m.",
          },
          {
            description: "Retiro para la casa",
            type: "casa",
            amount: 120000,
            time: "4:05 p. m.",
          },
        ],
      },
    ],
  ]);
  let currentDay;

  function totals() {
    const { cashSales, creditSales, payments, merchandiseCost, expenses } =
      currentDay;
    const sales = cashSales + creditSales;
    const withdrawals = expenses.reduce(
      (sum, expense) => sum + expense.amount,
      0,
    );
    const operatingExpenses = expenses.reduce(
      (sum, expense) => sum + (expense.type === "negocio" ? expense.amount : 0),
      0,
    );
    return {
      sales,
      withdrawals,
      expectedCash: cashSales + payments - withdrawals,
      profit: sales - merchandiseCost - operatingExpenses,
    };
  }

  function renderExpenses() {
    const rows = currentDay.expenses.map((expense) => {
      const row = el("expenseRowTemplate").content.cloneNode(true);
      row.querySelector("[data-field='description']").textContent =
        expense.description;
      const type = row.querySelector("[data-field='type']");
      type.textContent = expense.type === "casa" ? "Casa" : "Negocio";
      type.classList.add(expense.type === "casa" ? "warning" : "neutral");
      row.querySelector("[data-field='time']").textContent = expense.time;
      row.querySelector("[data-field='amount']").textContent = money(
        -expense.amount,
      );
      return row;
    });
    if (!rows.length)
      rows.push(el("emptyExpenseTemplate").content.cloneNode(true));
    el("expenseRows").replaceChildren(...rows);
  }

  function renderDifference() {
    const box = el("differenceBox");
    const valid = counted.checkValidity();
    closeButton.disabled = !valid || Boolean(currentDay.closing);
    box.className = "difference-box neutral-diff";
    el("difference").textContent = "—";
    el("differenceMessage").textContent =
      "Ingresa un importe válido para comparar.";

    if (!valid) return;
    const difference =
      Math.round(counted.valueAsNumber * 100) - totals().expectedCash;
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
    const { sales, withdrawals, expectedCash, profit } = totals();
    el("totalSales").textContent = money(sales);
    el("salesCount").textContent = currentDay.salesCount;
    el("expectedCash").textContent = el("expectedCashSecond").textContent =
      money(expectedCash);
    el("totalExpenses").textContent = el("expenseMovement").textContent = money(
      -withdrawals || 0,
    );
    el("expenseCount").textContent = currentDay.expenses.length;
    el("profit").textContent = money(profit);
    el("cashSales").textContent = money(currentDay.cashSales);
    el("creditSales").textContent = money(currentDay.creditSales);
    el("payments").textContent = money(currentDay.payments);

    const closed = Boolean(currentDay.closing);
    counted.readOnly = observations.readOnly = closed;
    expenseButtons.forEach((button) => {
      button.disabled = closed;
    });
    el("closingStatus").className =
      `status-pill ${closed ? "success" : "warning"}`;
    el("closingStatus").textContent = closed ? "Completado" : "Pendiente";
    el("dayStatus").textContent = closed
      ? "Cierre de demostración completado"
      : "Día listo para cerrar";
    el("dayStatusText").textContent = closed
      ? "El resumen se puede consultar hasta recargar la página."
      : "Confirma el efectivo contado para finalizar.";
    renderExpenses();
    renderDifference();
  }

  function selectDay() {
    if (!date.value || !date.checkValidity()) date.value = currentDate;
    if (!days.has(date.value)) {
      days.set(date.value, {
        cashSales: 0,
        creditSales: 0,
        payments: 0,
        merchandiseCost: 0,
        salesCount: 0,
        expenses: [],
      });
    }
    currentDay = days.get(date.value);
    counted.value = currentDay.counted ?? "";
    observations.value = currentDay.observations ?? "";
    render();
  }

  counted.addEventListener("input", () => {
    currentDay.counted = counted.value;
    renderDifference();
  });
  observations.addEventListener("input", () => {
    currentDay.observations = observations.value;
  });
  el("expenseForm").addEventListener("submit", (event) => {
    event.preventDefault();
    if (currentDay.closing) return;
    const description = el("expenseDescription").value.trim();
    if (!description) {
      toast("Falta la descripción", "Indica el motivo de la salida.", "error");
      return;
    }

    currentDay.expenses.push({
      description,
      type: el("expenseType").value,
      amount: Math.round(el("expenseAmount").valueAsNumber * 100),
      time: new Intl.DateTimeFormat("es-DO", {
        hour: "numeric",
        minute: "2-digit",
        timeZone: "America/Santo_Domingo",
      }).format(new Date()),
    });
    event.currentTarget.reset();
    setModal(el("expenseModal"), false);
    render();
    toast("Gasto registrado", "Se incluyó en el cierre de demostración.");
  });

  closeButton.addEventListener("click", () => {
    if (currentDay.closing || !counted.reportValidity()) return;
    currentDay.closing = true;
    currentDay.counted = counted.value;
    currentDay.observations = observations.value.trim();
    render();
    date.focus();
    toast("Cierre finalizado", "El resumen dura hasta recargar la página.");
  });

  date.value = date.max = currentDate;
  date.addEventListener("change", selectDay);
  selectDay();
})();
