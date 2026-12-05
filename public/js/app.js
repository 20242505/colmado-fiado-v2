/* Responsable: Pedro Eusebio. Comportamiento compartido y accesible del front end. */
(function () {
  "use strict";

  const formatMoney = (value) =>
    `RD$ ${new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(value) || 0)}`;

  const timeZone = "America/Santo_Domingo";
  const formatDate = (
    value,
    options = { day: "2-digit", month: "short", year: "numeric" },
  ) => {
    // Solo una fecha sin hora ("2026-08-12") se fija al mediodía UTC para que no cambie de día;
    // una fecha con hora, como la que devuelven las APIs, se usa tal cual.
    const date =
      value instanceof Date
        ? value
        : new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T12:00:00Z` : value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("es-DO", { ...options, timeZone }).format(
      date,
    );
  };

  const today = () =>
    new Intl.DateTimeFormat("sv-SE", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      timeZone,
    }).format(new Date());

  const initials = (name) =>
    name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase();

  const toast = (title, message, type = "success") => {
    const region = document.querySelector(".toast-region");
    if (!region) return;
    const item = document.createElement("div");
    item.className = `toast ${type === "error" ? "error" : ""}`;
    item.setAttribute("role", type === "error" ? "alert" : "status");
    const content = document.createElement("div");
    const heading = document.createElement("strong");
    const text = document.createElement("p");
    heading.textContent = title;
    text.textContent = message;
    content.append(heading, text);
    item.append(content);
    region.appendChild(item);
    window.setTimeout(() => item.remove(), 4200);
  };

  const focusable = (modal) =>
    Array.from(
      modal.querySelectorAll(
        'button, input:not([type="hidden"]), select, textarea',
      ),
    ).filter((control) => !control.disabled && control.getClientRects().length);

  let modalTrigger;
  const setModal = (modal, open) => {
    if (!modal || modal.classList.contains("open") === open) return;
    const shell = document.querySelector(".app-shell");
    if (open) modalTrigger = document.activeElement;
    modal.classList.toggle("open", open);
    modal.setAttribute("aria-hidden", String(!open));
    if (shell) shell.inert = open;
    document.body.classList.toggle("modal-open", open);
    const controls = focusable(modal);
    if (open)
      (
        controls.find((control) => control.matches("input, select")) ||
        controls[0]
      )?.focus();
    else modalTrigger?.focus();
  };

  const { roles, clave, guardar } = ColmadoPerfiles;
  const session = () => {
    try {
      return JSON.parse(sessionStorage.getItem(clave)) || null;
    } catch (_) {
      return null;
    }
  };

  const API = "/api";

  // fetch con JSON. Si el servicio responde error ({codigo, mensaje}), lanza un Error con ese mensaje.
  const api = async (url, options = {}) => {
    let response;
    try {
      response = await fetch(url, {
        ...options,
        headers: { "Content-Type": "application/json", ...options.headers },
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
      });
    } catch (_) {
      throw new Error("No se pudo conectar con el servicio.");
    }
    const data = response.status === 204 ? null : await response.json().catch(() => null);
    if (!response.ok) {
      if (response.status === 401 && data?.codigo === "SESION_REQUERIDA") {
        sessionStorage.removeItem(clave);
        location.replace("login.html");
      }
      const error = new Error(data?.mensaje || `Error ${response.status}`);
      error.codigo = data?.codigo;
      throw error;
    }
    return data;
  };

  const menus = [
    ["Negocio", [["panel.html", "Resumen", "▦", ["dueno"]]]],
    ["Operación", [
      ["venta_caja.html", "Punto de venta", "▤", ["dueno", "empleado"]],
      ["delivery.html", "Delivery · Demo", "↗", ["dueno", "empleado"]],
      ["historial.html", "Historial de ventas", "≡", ["dueno", "empleado"]],
      ["clientes.html", "Clientes", "○", ["dueno", "empleado"]],
      ["estado_cuenta.html", "Cuentas por cobrar", "◷", ["dueno", "empleado"]],
      ["inventario.html", "Inventario", "□", ["dueno", "inventario"]],
      ["proveedores.html", "Compras y proveedores", "◇", ["dueno"]],
    ]],
    ["Administración", [
      ["finanzas.html", "Finanzas", "◇", ["dueno"]],
      ["reportes.html", "Reportes", "▦", ["dueno"]],
      ["cierre_diario.html", "Cierre de caja", "✓", ["dueno"]],
      ["usuarios.html", "Equipo y accesos", "○", ["dueno"]],
    ]],
  ];
  const pagina = location.pathname.split("/").pop();
  const destinos = menus.flatMap(([, enlaces]) => enlaces);
  const acceso = (actual) => destinos.some(([archivo, , , permitidos]) =>
    archivo === pagina && permitidos.includes(actual.rolClave));
  const perfilGuardado = session();
  const sidebar = document.querySelector("[data-business-nav]");
  if (sidebar && perfilGuardado && !acceso(perfilGuardado)) {
    location.replace(roles[perfilGuardado.rolClave]?.inicio || "login.html");
  }
  if (sidebar && perfilGuardado && acceso(perfilGuardado)) {
    sidebar.innerHTML = `
      <a class="brand" href="${roles[perfilGuardado.rolClave].inicio}">
        <span class="brand-mark" aria-hidden="true">C</span>
        <span><strong class="brand-name">Mi Colmado</strong><span class="brand-caption">Administración</span></span>
      </a>
      <nav aria-label="Módulos">
        ${menus.map(([grupo, enlaces]) => {
          const visibles = enlaces.filter(([, , , permitidos]) => permitidos.includes(perfilGuardado.rolClave));
          if (!visibles.length) return "";
          return `<p class="nav-label">${grupo}</p><ul class="nav-list">${visibles.map(([href, texto, icono]) =>
            `<li><a class="nav-link${href === pagina ? " active" : ""}" href="${href}"${href === pagina ? ' aria-current="page"' : ""}>
              <span class="nav-symbol" aria-hidden="true">${icono}</span>${texto}</a></li>`).join("")}</ul>`;
        }).join("")}
      </nav>
      <div class="sidebar-bottom">
        <div class="user-card">
          <span class="avatar" data-session-initials></span>
          <span><strong class="user-name" data-session-name></strong><small class="user-role" data-session-role></small></span>
        </div>
        <a class="nav-link" href="login.html" data-logout>Cerrar sesión</a>
      </div>`;
  }
  if (sidebar) {
    api("/api/auth/perfil").then((perfil) => {
      const actual = guardar(perfil);
      if (!acceso(actual)) location.replace(roles[actual.rolClave]?.inicio || "login.html");
      else if (!perfilGuardado || actual.id_usuario !== perfilGuardado.id_usuario ||
               actual.rolClave !== perfilGuardado.rolClave || actual.rol !== perfilGuardado.rol ||
               actual.nombre !== perfilGuardado.nombre) location.reload();
    }).catch(() => {});
  }

  document.addEventListener("DOMContentLoaded", () => {
    const menu = document.querySelector("[data-menu-toggle]");
    const sidebar = document.querySelector(".sidebar");
    const overlay = document.querySelector(".sidebar-overlay");
    const toggleMenu = (open) => {
      document.body.classList.toggle("sidebar-open", open);
      menu?.setAttribute("aria-expanded", String(open));
      menu?.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
    };
    menu?.setAttribute("aria-expanded", "false");
    menu?.addEventListener("click", () => {
      const opening = !document.body.classList.contains("sidebar-open");
      toggleMenu(opening);
      if (opening) {
        sidebar
          ?.querySelector('[aria-current="page"]')
          ?.focus({ preventScroll: true });
      }
    });
    overlay?.addEventListener("click", () => {
      toggleMenu(false);
      menu?.focus();
    });
    window.addEventListener("pageshow", (event) => {
      if (event.persisted) toggleMenu(false);
    });

    document.querySelectorAll("[data-modal-open]").forEach((button) => {
      button.addEventListener("click", () =>
        setModal(document.getElementById(button.dataset.modalOpen), true),
      );
    });
    document.querySelectorAll("[data-modal-close]").forEach((button) => {
      button.addEventListener("click", () =>
        setModal(button.closest(".modal"), false),
      );
    });
    document.querySelectorAll(".modal").forEach((modal) => {
      modal.addEventListener("mousedown", (event) => {
        if (event.target === modal) setModal(modal, false);
      });
    });
    document.addEventListener("keydown", (event) => {
      const modal = document.querySelector(".modal.open");
      if (!modal) {
        if (
          event.key === "Escape" &&
          document.body.classList.contains("sidebar-open")
        ) {
          toggleMenu(false);
          menu?.focus();
        }
        return;
      }
      if (event.key === "Escape") setModal(modal, false);
      if (event.key !== "Tab") return;

      const controls = focusable(modal);
      const first = controls[0];
      const last = controls.at(-1);
      const destination =
        event.shiftKey && document.activeElement === first
          ? last
          : !event.shiftKey && document.activeElement === last
            ? first
            : null;
      if (destination) {
        event.preventDefault();
        destination.focus();
      }
    });

    const currentSession = session();
    document.querySelectorAll("[data-session-name]").forEach((node) => {
      node.textContent = currentSession?.nombre || "";
    });
    document.querySelectorAll("[data-session-role]").forEach((node) => {
      node.textContent = currentSession?.rol || "";
    });
    document.querySelectorAll("[data-session-initials]").forEach((node) => {
      node.textContent = currentSession ? initials(currentSession.nombre) : "";
    });
    document.querySelectorAll("[data-today]").forEach((node) => {
      node.textContent = formatDate(new Date(), {
        weekday: "long",
        day: "numeric",
        month: "long",
      });
    });
    document.querySelectorAll("[data-logout]").forEach((link) => {
      link.addEventListener("click", async (event) => {
        event.preventDefault();
        try {
          await api("/api/auth/logout", { method: "POST" });
          sessionStorage.removeItem(clave);
          location.replace("login.html");
        } catch (error) {
          toast("No se pudo cerrar la sesión", error.message, "error");
        }
      });
    });
  });

  window.ColmadoUI = {
    API,
    api,
    session,
    formatDate,
    formatMoney,
    initials,
    setModal,
    today,
    toast,
  };
})();
