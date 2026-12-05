/* Responsable: Pedro Eusebio. Inventario. */
(() => {
  "use strict";

  const { API, api, formatMoney, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  let products = [];
  let unidades = [];
  let fichaCatalogo = null;
  let intentoProducto = null;
  let vistaImportacion = null;
  let categoryIds = new Map(); // nombre de categoría -> id_categoria

  async function load() {
    try {
      const [productos, categorias, medidas] = await Promise.all([
        api(`${API}/productos`),
        api(`${API}/productos/categorias`),
        api(`${API}/productos/unidades`),
      ]);
      unidades = medidas.data;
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
        stockExacto: p.existencia_exacta,
        minimo: p.existencia_minima,
        maximo: p.existencia_maxima,
        modalidad: p.modalidad,
        unidadBase: p.unidad_base,
        unidadVenta: p.unidad_venta,
        subcategoria: p.subcategoria,
        descripcion: p.descripcion,
        precioCompraExacto: p.precio_compra_exacto,
        precioVentaExacto: p.precio_venta_exacto,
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
    const created = await api(`${API}/productos/categorias`, {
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

  function opcionesMedida(base, venta) {
    const modo = el("modalidadProducto").value;
    const dimension = {unidad:"conteo", peso:"peso", volumen:"volumen"}[modo];
    const opciones = unidades.filter((u) => !dimension || u.dimension === dimension);
    for (const [campo, valor] of [["unidadBaseProducto", base], ["unidadVentaProducto", venta]]) {
      el(campo).replaceChildren(...opciones.map((u) => new Option(u.nombre, u.codigo)));
      if (opciones.some((u) => u.codigo === valor)) el(campo).value = valor;
    }
  }

  el("modalidadProducto").addEventListener("change", () => {
    const inicial = {unidad:"unidad", peso:"lb", volumen:"l", presentacion:"unidad"}[el("modalidadProducto").value];
    opcionesMedida(inicial, inicial);
  });

  function openProduct(product) {
    el("productModalTitle").textContent = product
      ? "Editar producto"
      : "Nuevo producto";
    el("productId").value = product?.id ?? "";
    el("productCode").value = product?.codigo ?? "";
    el("productCode").readOnly = Boolean(product); // el código no se cambia después de creado
    el("productName").value = product?.nombre ?? "";
    el("categoryName").value = product?.categoria ?? "";
    el("purchasePrice").value = product?.precioCompraExacto ?? "";
    el("salePrice").value = product?.precioVentaExacto ?? "";
    el("productStock").value = product?.stockExacto ?? "0";
    el("minStock").value = product?.minimo ?? "0";
    el("maxStock").value = product?.maximo ?? "";
    el("descripcionProducto").value = product?.descripcion ?? "";
    el("subcategoriaProducto").value = product?.subcategoria ?? "";
    el("modalidadProducto").value = product?.modalidad ?? "unidad";
    opcionesMedida(product?.unidadBase ?? "unidad", product?.unidadVenta ?? "unidad");
    el("panelHerramientasProducto").hidden = !product;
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
    const existencia = el("productStock").value;
    const body = {
      codigo,
      nombre,
      precio_compra: el("purchasePrice").value,
      precio_venta: el("salePrice").value,
      stock_minimo: el("minStock").value,
      stock_maximo: el("maxStock").value || null,
      modalidad: el("modalidadProducto").value,
      unidad_base: el("unidadBaseProducto").value,
      unidad_venta: el("unidadVentaProducto").value,
      descripcion: el("descripcionProducto").value.trim() || null,
      subcategoria: el("subcategoriaProducto").value.trim() || null,
    };
    const boton = event.submitter;
    boton.disabled = true;
    try {
      body.categoria_id = await categoryId(categoria);
      if (id) {
        const anterior = products.find((p) => p.id === id).stockExacto;
        if (existencia !== anterior) Object.assign(body, { stock: existencia, stock_anterior: anterior });
      } else {
        body.stock = existencia;
      }
      const ruta = API + "/productos" + (id ? "/" + id : "");
      const firma = JSON.stringify([ruta, body]);
      if (intentoProducto?.firma !== firma) intentoProducto = {firma, clave: crypto.randomUUID()};
      await api(ruta, {method: id ? "PUT" : "POST", body, headers: {"Idempotency-Key": intentoProducto.clave}});
      intentoProducto = null;
    } catch (error) {
      toast("No se guardó", error.message, "error");
      return;
    } finally {
      boton.disabled = false;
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

  const rutaCatalogo = () => API + "/productos/" + fichaCatalogo.id;
  function estadoCatalogo(mensaje, fallo = false) {
    el("estadoCatalogo").textContent = mensaje;
    el("estadoCatalogo").classList.toggle("form-error", fallo);
  }

  async function cargarCatalogo() {
    const [presentaciones, codigos] = await Promise.all([
      api(rutaCatalogo() + "/presentaciones"), api(rutaCatalogo() + "/codigos"),
    ]);
    el("presentacionCodigo").replaceChildren(new Option("Producto individual", ""),
      ...presentaciones.data.map((p) => new Option(p.nombre, p.id)));
    el("codigoEtiqueta").replaceChildren(...codigos.data.map((c) =>
      new Option(c.codigo + (c.interno ? " · interno" : ""), c.codigo)));
  }

  el("herramientasProducto").addEventListener("click", () => {
    fichaCatalogo = products.find((p) => p.id === Number(el("productId").value));
    el("productoCatalogo").textContent = fichaCatalogo.nombre + " · Unidad base " + fichaCatalogo.unidadBase;
    el("listaKardex").replaceChildren();
    for (const form of ["formPresentacion", "formCodigo", "formEtiqueta"]) el(form).reset();
    setModal(el("productModal"), false);
    setModal(el("modalCatalogo"), true);
    estadoCatalogo("");
    cargarCatalogo().catch((error) => estadoCatalogo(error.message, true));
  });

  function atenderFormulario(id, accion) {
    el(id).addEventListener("submit", async (evento) => {
      evento.preventDefault();
      evento.submitter.disabled = true;
      try {
        await accion();
      } catch (error) {
        estadoCatalogo(error.message, true);
      } finally {
        evento.submitter.disabled = false;
      }
    });
  }

  atenderFormulario("formPresentacion", async () => {
    await api(rutaCatalogo() + "/presentaciones", {method: "POST", body: {
      nombre: el("nombrePresentacion").value.trim(),
      cantidad_base: el("cantidadPresentacion").value,
      precio_venta: el("precioPresentacion").value || null,
    }});
    el("formPresentacion").reset();
    await cargarCatalogo();
    estadoCatalogo("Presentación registrada.");
  });

  atenderFormulario("formCodigo", async () => {
    await api(rutaCatalogo() + "/codigos", {method: "POST", body: {
      codigo: el("nuevoCodigo").value.trim(), formato: el("formatoCodigo").value,
      presentacion_id: Number(el("presentacionCodigo").value) || null,
    }});
    el("formCodigo").reset();
    await cargarCatalogo();
    estadoCatalogo("Código asociado.");
  });

  el("formatoEtiqueta").addEventListener("change", () => {
    el("copiasEtiqueta").disabled = el("formatoEtiqueta").value !== "pdf";
    if (el("copiasEtiqueta").disabled) el("copiasEtiqueta").value = "1";
  });
  atenderFormulario("formEtiqueta", async () => {
    const formato = el("formatoEtiqueta").value;
    const resultado = await fetch(rutaCatalogo() + "/etiquetas", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({codigo: el("codigoEtiqueta").value, formato, copias: Number(el("copiasEtiqueta").value)}),
    });
    if (!resultado.ok) throw new Error((await resultado.json()).mensaje || "No se pudo generar la etiqueta.");
    const blob = URL.createObjectURL(await resultado.blob());
    const enlace = document.createElement("a");
    enlace.href = blob;
    enlace.download = "etiqueta-" + fichaCatalogo.id + "." + formato;
    enlace.click();
    setTimeout(() => URL.revokeObjectURL(blob), 1000);
    estadoCatalogo("Etiqueta generada.");
  });

  el("verKardex").addEventListener("click", async () => {
    try {
      const {data, unidad} = await api(rutaCatalogo() + "/kardex");
      el("listaKardex").replaceChildren(...data.map((m) => {
        const fila = document.createElement("li");
        fila.textContent = m.tipo.replaceAll("_", " ") + " · " + m.cantidad + " " + unidad
          + " · existencia " + m.anterior + " → " + m.posterior;
        return fila;
      }));
      estadoCatalogo(data.length ? "" : "Este producto todavía no tiene movimientos.");
    } catch (error) {
      estadoCatalogo(error.message, true);
    }
  });

  function mostrarImportacion(mensaje, error = false) {
    const estado = el("estadoImportacion");
    estado.textContent = mensaje;
    estado.classList.toggle("is-error", error);
  }

  el("importarCatalogo").addEventListener("click", () => setModal(el("modalImportacion"), true));

  el("archivoImportacion").addEventListener("change", () => {
    vistaImportacion = null;
    el("aplicarImportacion").disabled = true;
    el("detalleImportacion").hidden = true;
    el("reporteImportacion").hidden = true;
    el("filasImportacion").replaceChildren();
    mostrarImportacion("");
  });

  async function enviarCatalogo(accion, archivo, formato, vista) {
    const query = new URLSearchParams({formato});
    const headers = {"Content-Type": "application/octet-stream"};
    if (vista) {
      query.set("huella", vista.huella);
      headers["Idempotency-Key"] = vista.clave;
    }
    const res = await fetch(API + "/productos/importacion/" + accion + "?" + query, {
      method: "POST", headers, body: archivo,
    });
    const datos = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(datos.mensaje || "No se pudo procesar el archivo.");
    return datos;
  }

  el("formImportacion").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const control = el("archivoImportacion");
    const archivo = control.files[0];
    const formato = archivo.name.split(".").pop().toLowerCase();
    const boton = el("previsualizarImportacion");
    const anterior = vistaImportacion;
    boton.disabled = true;
    el("aplicarImportacion").disabled = true;
    try {
      const vista = await enviarCatalogo("vista-previa", archivo, formato);
      if (control.files[0] !== archivo) return;
      const clave = anterior?.huella === vista.huella ? anterior.clave : crypto.randomUUID();
      vistaImportacion = {...vista, archivo, formato, clave};
      el("filasImportacion").replaceChildren(...vista.filas.map((fila) => {
        const li = document.createElement("li");
        li.textContent = "Fila " + fila.fila + " · " + [fila.codigo, fila.nombre, ...fila.errores].filter(Boolean).join(" · ");
        return li;
      }));
      const fallidas = vista.filas.length - vista.validas;
      el("detalleImportacion").hidden = false;
      el("detalleImportacion").open = fallidas > 0;
      el("reporteImportacion").hidden = fallidas === 0;
      el("aplicarImportacion").disabled = fallidas > 0;
      mostrarImportacion(vista.validas + " filas válidas de " + vista.filas.length +
        (fallidas ? ". Corrige las filas con errores antes de confirmar." : ". Revisa las filas y confirma el alta."), fallidas > 0);
    } catch (error) {
      if (control.files[0] === archivo) mostrarImportacion(error.message, true);
    } finally {
      boton.disabled = false;
    }
  });

  el("aplicarImportacion").addEventListener("click", async () => {
    const vista = vistaImportacion;
    const boton = el("aplicarImportacion");
    if (!vista) return;
    boton.disabled = true;
    el("archivoImportacion").disabled = true;
    el("previsualizarImportacion").disabled = true;
    try {
      const resultado = await enviarCatalogo("confirmar", vista.archivo, vista.formato, vista);
      vistaImportacion = null;
      el("formImportacion").reset();
      el("detalleImportacion").hidden = true;
      mostrarImportacion(resultado.importados + " productos agregados al inventario.");
      await load();
    } catch (error) {
      mostrarImportacion(error.message, true);
      boton.disabled = false;
    } finally {
      el("archivoImportacion").disabled = false;
      el("previsualizarImportacion").disabled = false;
    }
  });

  el("reporteImportacion").addEventListener("click", () => {
    if (!vistaImportacion) return;
    const fallos = vistaImportacion.filas.filter((fila) => fila.errores.length);
    const reporte = fallos.map((fila) => "Fila " + fila.fila + " · " + fila.errores.join(" "));
    const enlace = document.createElement("a");
    const url = URL.createObjectURL(new Blob([reporte.join("\n")], {type: "text/plain;charset=utf-8"}));
    enlace.href = url;
    enlace.download = "errores-catalogo.txt";
    enlace.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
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

  load();
})();
