/* Responsable: Pedro Eusebio. Inventario de demostración. */
(() => {
  "use strict";

  const { formatMoney, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  let products = [
    {
      id: 1,
      codigo: "ARR-001",
      nombre: "Arroz selecto 1 lb",
      categoria: "Comestibles",
      precioCompra: 31,
      precioVenta: 42,
      existencia: 38,
      minimo: 12,
      activo: true,
    },
    {
      id: 2,
      codigo: "ACE-004",
      nombre: "Aceite vegetal 16 oz",
      categoria: "Comestibles",
      precioCompra: 82,
      precioVenta: 105,
      existencia: 7,
      minimo: 10,
      activo: true,
    },
    {
      id: 3,
      codigo: "LEC-002",
      nombre: "Leche entera 1 L",
      categoria: "Lácteos",
      precioCompra: 64,
      precioVenta: 82,
      existencia: 0,
      minimo: 8,
      activo: true,
    },
    {
      id: 4,
      codigo: "JAB-011",
      nombre: "Jabón de cuaba",
      categoria: "Limpieza",
      precioCompra: 24,
      precioVenta: 35,
      existencia: 19,
      minimo: 6,
      activo: true,
    },
    {
      id: 5,
      codigo: "REF-008",
      nombre: "Refresco cola 2 L",
      categoria: "Bebidas",
      precioCompra: 68,
      precioVenta: 90,
      existencia: 9,
      minimo: 9,
      activo: true,
    },
    {
      id: 6,
      codigo: "HUE-001",
      nombre: "Cartón de huevos (30 ud.)",
      categoria: "Comestibles",
      precioCompra: 215,
      precioVenta: 265,
      existencia: 14,
      minimo: 5,
      activo: true,
    },
    {
      id: 7,
      codigo: "CAF-003",
      nombre: "Café molido 1/2 lb",
      categoria: "Bebidas",
      precioCompra: 118,
      precioVenta: 145,
      existencia: 23,
      minimo: 8,
      activo: true,
    },
    {
      id: 8,
      codigo: "DET-006",
      nombre: "Detergente en polvo 500 g",
      categoria: "Limpieza",
      precioCompra: 72,
      precioVenta: 95,
      existencia: 5,
      minimo: 7,
      activo: true,
    },
  ];
  let nextId = products.length + 1;

  function stockStatus(product) {
    if (product.existencia === 0)
      return { key: "out", label: "Agotado", tone: "danger" };
    if (product.existencia <= product.minimo)
      return { key: "low", label: "Stock bajo", tone: "warning" };
    return { key: "ok", label: "Disponible", tone: "success" };
  }

  function updateCategories() {
    const categories = [
      ...new Set(products.map((product) => product.categoria)),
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
  el("productForm").addEventListener("submit", (event) => {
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
    if (
      products.some(
        (product) =>
          product.id !== id &&
          product.codigo.toUpperCase() === codigo.toUpperCase(),
      )
    ) {
      toast(
        "Código repetido",
        "Ya existe un producto con ese código.",
        "error",
      );
      return;
    }
    const product = {
      codigo,
      nombre,
      categoria,
      precioCompra: el("purchasePrice").valueAsNumber,
      precioVenta: el("salePrice").valueAsNumber,
      existencia: el("productStock").valueAsNumber,
      minimo: el("minStock").valueAsNumber,
      activo: true,
    };
    if (id)
      products = products.map((item) =>
        item.id === id ? { ...product, id } : item,
      );
    else products.unshift({ ...product, id: nextId++ });
    setModal(el("productModal"), false);
    updateCategories();
    render();
    if (id)
      (
        el("productRows").querySelector(`[data-id="${id}"]`) ||
        el("newProductButton")
      ).focus();
    toast("Producto guardado", "El cambio dura hasta recargar la página.");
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
    link.download = `inventario-demo-${today()}.csv`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  updateCategories();
  render();
})();
