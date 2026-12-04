/* Responsable: Pedro Eusebio. Inventario (servicio de inventario, puerto 5002). */
(() => {
  "use strict";

  const { API, api, formatMoney, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  let products = [];
  let categoryIds = new Map(); // nombre de categoría -> id_categoria

  async function load() {
    try {
      const [productos, categorias] = await Promise.all([
        api(`${API.inventario}/productos`),
        api(`${API.inventario}/productos/categorias`),
      ]);
      categoryIds = new Map(categorias.data.map((c) => [c.nombre, c.id_categoria]));
      const names = new Map(categorias.data.map((c) => [c.id_categoria, c.nombre]));
      products = productos.data.map((p) => ({
        id: p.id_producto,
        codigo: p.codigo,
        nombre: p.nombre,
        categoria: names.get(p.id_categoria) || "Sin categoría",
        precioCompra: p.precio_compra,
        precioVenta: p.precio_venta,
        existencia: p.existencia,
        minimo: p.existencia_minima,
        activo: p.activo,
      }));
    } catch (error) {
      toast("No se cargó el inventario", error.message, "error");
    }
    updateCategories();
    render();
  }

  // Si la categoría escrita no existe todavía, se crea.
  async function categoryId(name) {
    if (categoryIds.has(name)) return categoryIds.get(name);
    const created = await api(`${API.inventario}/productos/categorias`, {
      method: "POST",
      body: { nombre: name },
    });
    return created.id_categoria;
  }

  function stockStatus(product) {
    if (product.existencia === 0)
      return { key: "out", label: "Agotado", tone: "danger" };
    if (product.existencia <= product.minimo)
      return { key: "low", label: "Stock bajo", tone: "warning" };
    return { key: "ok", label: "Disponible", tone: "success" };
  }

  function updateCategories() {
    const categories = [
      ...new Set([...categoryIds.keys(), ...products.map((p) => p.categoria)]),
    ].sort();
    const filter = el("categoryFilter");
    const selected = filter.value;
    filter.replaceChildren(
      new Option("Todas las categorías", ""),
      ...categories.map((category) => new Option(category, category)),
    );
    filter.value = categories.includes(selected) ? selected : "";
    el("productCategory").replaceChildren(
      ...categories.map((category) => {
        const option = document.createElement("option");
        option.value = category;
        return option;
      }),
    );
  }

  function render() {
    const query = el("searchInput").value.trim().toLocaleLowerCase("es");
    const category = el("categoryFilter").value;
    const stock = el("stockFilter").value;
    const filtered = products.filter(
      (product) =>
        (!query ||
          `${product.nombre} ${product.codigo}`
            .toLocaleLowerCase("es")
            .includes(query)) &&
        (!category || product.categoria === category) &&
        (!stock || stockStatus(product).key === stock),
    );

    const template = el("productRowTemplate");
    const rows = filtered.map((product) => {
      const { key, tone, label } = stockStatus(product);
      const row = template.content.cloneNode(true);
      row.querySelector(".product-avatar").textContent = product.nombre[0];
      row.querySelector("[data-field='name']").textContent = product.nombre;
      row.querySelector("[data-field='code']").textContent = product.codigo;
      row.querySelector("[data-field='category']").textContent =
        product.categoria;
      row.querySelector("[data-field='price']").textContent = formatMoney(
        product.precioVenta,
      );
      row.querySelector("[data-field='cost']").textContent =
        `Costo ${formatMoney(product.precioCompra)}`;
      const count = row.querySelector(".stock-count");
      count.textContent = product.existencia;
      count.classList.add(key);
      row.querySelector("[data-field='minimum']").textContent =
        `Mínimo: ${product.minimo}`;
      const badge = row.querySelector(".status-pill");
      badge.textContent = label;
      badge.classList.add(tone);
      const button = row.querySelector(".edit-product");
      button.dataset.id = product.id;
      button.setAttribute("aria-label", `Editar ${product.nombre}`);
      return row;
    });
    el("productRows").replaceChildren(...rows);

    el("resultCount").textContent = filtered.length;
    el("tableWrap").hidden = filtered.length === 0;
    el("emptyState").hidden = filtered.length > 0;
    const active = products.filter((product) => product.activo);
    el("kpiProducts").textContent = active.length;
    el("kpiLow").textContent = active.filter(
      (product) => stockStatus(product).key !== "ok",
    ).length;
    el("kpiUnits").textContent = active
      .reduce((sum, product) => sum + product.existencia, 0)
      .toLocaleString("es-DO");
    el("kpiValue").textContent = formatMoney(
      active.reduce(
        (sum, product) => sum + product.existencia * product.precioVenta,
        0,
      ),
    );
  }

  function openProduct(product) {
    el("productModalTitle").textContent = product
      ? "Editar producto"
      : "Nuevo producto";
    el("productId").value = product?.id ?? "";
    el("productCode").value = product?.codigo ?? "";
    el("productCode").readOnly = Boolean(product); // el código no se cambia después de creado
    el("productName").value = product?.nombre ?? "";
    el("categoryName").value = product?.categoria ?? "";
    el("purchasePrice").value = product?.precioCompra ?? "";
    el("salePrice").value = product?.precioVenta ?? "";
    el("productStock").value = product?.existencia ?? "";
    el("minStock").value = product?.minimo ?? "";
    setModal(el("productModal"), true);
  }

  el("newProductButton").addEventListener("click", () => openProduct());
  el("productRows").addEventListener("click", (event) => {
    const button = event.target.closest(".edit-product");
    if (button)
      openProduct(
        products.find((product) => product.id === Number(button.dataset.id)),
      );
  });
  el("searchInput").addEventListener("input", render);
  el("categoryFilter").addEventListener("change", render);
  el("stockFilter").addEventListener("change", render);
  el("productForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = Number(el("productId").value);
    const codigo = el("productCode").value.trim();
    const nombre = el("productName").value.trim();
    const categoria = el("categoryName").value.trim();
    if (!codigo || !nombre || !categoria) {
      toast(
        "Completa los campos",
        "Indica el código, el nombre y la categoría.",
        "error",
      );
      return;
    }
    const existencia = el("productStock").valueAsNumber;
    const body = {
      nombre,
      precio_compra: el("purchasePrice").valueAsNumber,
      precio_venta: el("salePrice").valueAsNumber,
      stock_minimo: el("minStock").valueAsNumber,
    };
    try {
      body.categoria_id = await categoryId(categoria);
      if (id) {
        await api(`${API.inventario}/productos/${id}`, { method: "PUT", body });
        // La existencia no se edita directo: se registra como ajuste (entrada o salida) con su motivo.
        const before = products.find((p) => p.id === id).existencia;
        if (existencia !== before) {
          await api(`${API.inventario}/productos/${id}/stock/ajustar`, {
            method: "POST",
            body: {
              cantidad: Math.abs(existencia - before),
              tipo: existencia > before ? "ENTRADA" : "SALIDA",
              motivo: "Ajuste manual desde la pantalla de inventario",
            },
          });
        }
      } else {
        await api(`${API.inventario}/productos`, {
          method: "POST",
          body: { ...body, codigo, stock: existencia },
        });
      }
    } catch (error) {
      toast("No se guardó", error.message, "error");
      return;
    }
    setModal(el("productModal"), false);
    await load();
    if (id)
      (
        el("productRows").querySelector(`[data-id="${id}"]`) ||
        el("newProductButton")
      ).focus();
    toast("Producto guardado", nombre);
  });

  function csvCell(value) {
    let cell = String(value);
    if (typeof value === "string" && /^[\s\u0000]*[=+@-]/.test(cell))
      cell = "'" + cell;
    return `"${cell.replaceAll('"', '""')}"`;
  }

  el("exportButton").addEventListener("click", () => {
    const rows = [
      [
        "Código",
        "Producto",
        "Categoría",
        "Precio compra",
        "Precio venta",
        "Existencia",
        "Mínimo",
      ],
      ...products.map((product) => [
        product.codigo,
        product.nombre,
        product.categoria,
        product.precioCompra,
        product.precioVenta,
        product.existencia,
        product.minimo,
      ]),
    ];
    const csv = rows.map((row) => row.map(csvCell).join(",")).join("\r\n");
    const link = document.createElement("a");
    const url = URL.createObjectURL(
      new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" }),
    );
    link.href = url;
    link.download = `inventario-${today()}.csv`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  el("dataMode").textContent = "Datos reales";
  load();
})();
