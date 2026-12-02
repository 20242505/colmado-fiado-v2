/* Responsable: Pedro Eusebio. Gestión de usuarios de demostración. */
(() => {
  "use strict";

  const { formatDate, initials, setModal, today, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const roles = { dueno: "Propietario", empleado: "Empleado" };
  const users = [
    {
      id: 1,
      nombre: "Pedro Eusebio",
      usuario: "pedro",
      rol: "dueno",
      activo: true,
      fecha: "2026-08-12",
    },
    {
      id: 2,
      nombre: "Ana Martínez",
      usuario: "ana.caja",
      rol: "empleado",
      activo: true,
      fecha: "2026-09-03",
    },
    {
      id: 3,
      nombre: "José Ramírez",
      usuario: "jose.turno",
      rol: "empleado",
      activo: true,
      fecha: "2026-10-18",
    },
    {
      id: 4,
      nombre: "Laura Gómez",
      usuario: "laura",
      rol: "empleado",
      activo: false,
      fecha: "2026-07-21",
    },
  ];
  let nextId = users.length + 1;

  function render() {
    const query = el("userSearch").value.trim().toLocaleLowerCase("es");
    const role = el("roleFilter").value;
    const state = el("statusFilter").value;
    const filtered = users.filter(
      (user) =>
        (!query ||
          `${user.nombre} ${user.usuario}`
            .toLocaleLowerCase("es")
            .includes(query)) &&
        (!role || user.rol === role) &&
        (!state || (state === "active") === user.activo),
    );

    const rows = filtered.map((user) => {
      const row = el("userRowTemplate").content.cloneNode(true);
      row.querySelector("tr").dataset.id = user.id;
      row.querySelector(".avatar").textContent = initials(user.nombre);
      row.querySelector("[data-field='name']").textContent = user.nombre;
      row.querySelector("[data-field='id']").textContent =
        `ID #${String(user.id).padStart(3, "0")}`;
      row.querySelector("[data-field='username']").textContent =
        `@${user.usuario}`;
      row.querySelector("[data-field='created']").textContent = formatDate(
        user.fecha,
      );

      const roleBadge = row.querySelector(".role-badge");
      roleBadge.textContent = roles[user.rol];
      roleBadge.classList.add(user.rol);

      const toggle = row.querySelector(".status-toggle");
      toggle.classList.toggle("on", user.activo);
      toggle.setAttribute(
        "aria-label",
        `${user.activo ? "Desactivar" : "Activar"} a ${user.nombre}`,
      );
      toggle.querySelector("[data-field='status']").textContent = user.activo
        ? "Activo"
        : "Inactivo";
      row
        .querySelector(".edit-user")
        .setAttribute("aria-label", `Editar a ${user.nombre}`);
      return row;
    });

    el("userRows").replaceChildren(...rows);
    el("usersTable").hidden = filtered.length === 0;
    el("usersEmpty").hidden = filtered.length > 0;
    const active = users.filter((user) => user.activo);
    el("activeUsers").textContent = active.length;
    el("ownerUsers").textContent = active.filter(
      (user) => user.rol === "dueno",
    ).length;
    el("employeeUsers").textContent = active.filter(
      (user) => user.rol === "empleado",
    ).length;
  }

  function openUser(user) {
    el("userForm").reset();
    el("userModalTitle").textContent = user
      ? "Editar usuario"
      : "Nuevo usuario";
    el("userId").value = user?.id ?? "";
    el("fullName").value = user?.nombre ?? "";
    el("userName").value = user?.usuario ?? "";
    el("userRole").value = user?.rol ?? "empleado";
    el("userActive").checked = user?.activo ?? true;
    el("userPassword").type = "password";
    el("userPassword").required = !user;
    el("showUserPassword").setAttribute("aria-label", "Mostrar contraseña");
    el("passwordLabel").classList.toggle("required", !user);
    setModal(el("userModal"), true);
  }

  function removesLastOwner(user, changes) {
    return (
      user?.rol === "dueno" &&
      user.activo &&
      (!changes.activo || changes.rol !== "dueno") &&
      !users.some(
        (other) =>
          other.id !== user.id && other.activo && other.rol === "dueno",
      )
    );
  }

  function restoreRowFocus(id, selector) {
    const button = el("userRows").querySelector(
      `[data-id="${id}"] ${selector}`,
    );
    (button || el("userSearch")).focus();
  }

  function toggleUser(user) {
    const changes = { rol: user.rol, activo: !user.activo };
    if (removesLastOwner(user, changes)) {
      toast(
        "Conserva un propietario activo",
        "Habilita otro propietario antes de desactivar esta cuenta.",
        "error",
      );
      return;
    }
    user.activo = changes.activo;
    render();
    restoreRowFocus(user.id, ".status-toggle");
    toast(
      user.activo ? "Usuario activado" : "Usuario desactivado",
      "El cambio dura hasta recargar la página.",
    );
  }

  el("userRows").addEventListener("click", (event) => {
    const button = event.target.closest("button");
    const row = button?.closest("tr");
    if (!row) return;
    const user = users.find((item) => item.id === Number(row.dataset.id));
    if (button.classList.contains("edit-user")) openUser(user);
    else toggleUser(user);
  });
  el("newUserButton").addEventListener("click", () => openUser());
  el("userSearch").addEventListener("input", render);
  el("roleFilter").addEventListener("change", render);
  el("statusFilter").addEventListener("change", render);
  el("showUserPassword").addEventListener("click", (event) => {
    const input = el("userPassword");
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    event.currentTarget.setAttribute(
      "aria-label",
      visible ? "Ocultar contraseña" : "Mostrar contraseña",
    );
  });
  el("userForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const id = Number(el("userId").value);
    const user = users.find((item) => item.id === id);
    const changes = {
      nombre: el("fullName").value.trim(),
      usuario: el("userName").value.trim(),
      rol: el("userRole").value,
      activo: el("userActive").checked,
    };
    if (!changes.nombre || !changes.usuario) {
      toast("Completa los campos", "Indica el nombre y el usuario.", "error");
      return;
    }
    if (
      users.some(
        (item) =>
          item.id !== id &&
          item.usuario.toLowerCase() === changes.usuario.toLowerCase(),
      )
    ) {
      toast(
        "Usuario repetido",
        "Ese nombre de usuario ya está en uso.",
        "error",
      );
      return;
    }
    if (removesLastOwner(user, changes)) {
      toast(
        "Conserva un propietario activo",
        "Habilita otro propietario antes de cambiar esta cuenta.",
        "error",
      );
      return;
    }
    if (user) Object.assign(user, changes);
    else users.unshift({ ...changes, id: nextId++, fecha: today() });

    el("userPassword").value = "";
    setModal(el("userModal"), false);
    render();
    if (id) restoreRowFocus(id, ".edit-user");
    toast("Usuario guardado", "El cambio dura hasta recargar la página.");
  });

  const tabs = [el("usersTab"), el("permissionsTab")];
  function selectTab(selected) {
    for (const tab of tabs) {
      const active = tab === selected;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
      el(tab.getAttribute("aria-controls")).hidden = !active;
    }
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => selectTab(tab));
    tab.addEventListener("keydown", (event) => {
      const target = {
        ArrowLeft: tabs[1 - index],
        ArrowRight: tabs[1 - index],
        Home: tabs[0],
        End: tabs[1],
      }[event.key];
      if (!target) return;
      event.preventDefault();
      selectTab(target);
      target.focus();
    });
  });
  selectTab(tabs[0]);
  render();
})();
