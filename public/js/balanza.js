(() => {
  let puerto;
  let lector;
  const formato = /^\s*([0-9]{1,9}(?:[.,][0-9]{1,6})?)\s*(lb|kg|g|oz)\s*$/i;

  async function conectar() {
    if (!navigator.serial) throw new Error("Este navegador no admite la conexión serial.");
    if (puerto?.readable) return;
    puerto = await navigator.serial.requestPort();
    await puerto.open({ baudRate: 9600 });
  }

  async function cancelar() {
    if (lector) await lector.cancel().catch(() => {});
  }

  async function leer() {
    if (!puerto?.readable || lector) throw new Error("Conecta una balanza serial compatible.");
    const actual = puerto.readable.getReader();
    lector = actual;
    const decoder = new TextDecoder();
    const timeout = setTimeout(() => actual.cancel().catch(() => {}), 4500);
    let acumulado = "";
    let anterior = "";
    let repeticiones = 0;
    try {
      while (true) {
        const { value, done } = await actual.read();
        if (done) throw new Error("La balanza no entregó un peso estable.");
        acumulado += decoder.decode(value, { stream: true });
        const lineas = acumulado.split(/\r?\n/);
        acumulado = lineas.pop();
        if (acumulado.length > 80) acumulado = "";
        for (const linea of lineas) {
          const coincidencia = formato.exec(linea);
          if (!coincidencia || Number(coincidencia[1].replace(",", ".")) <= 0) {
            anterior = "";
            repeticiones = 0;
            continue;
          }
          const lectura = coincidencia[1].replace(",", ".") + " " + coincidencia[2].toLowerCase();
          repeticiones = lectura === anterior ? repeticiones + 1 : 1;
          anterior = lectura;
          if (repeticiones === 3) {
            return {peso: coincidencia[1].replace(",", "."), unidad: coincidencia[2].toLowerCase()};
          }
        }
      }
    } finally {
      clearTimeout(timeout);
      actual.releaseLock();
      lector = undefined;
    }
  }

  navigator.serial?.addEventListener("disconnect", (ev) => {
    if (ev.target === puerto) {
      cancelar();
      puerto = undefined;
    }
  });
  window.BalanzaColmado = { conectar, cancelar, leer };
})();
