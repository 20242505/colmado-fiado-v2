/* Responsable: Pedro Eusebio. Gestión de usuarios. */
(() => {
  "use strict";

  const { API, api, session, formatDate, initials, setModal, toast } = ColmadoUI;
  const el = (id) => document.getElementById(id);
  const { roles, guardar } = ColmadoPerfiles;
  let users = [];
  const yo = session();

  // La API usa nombre_usuario / fecha_creacion; la tabla usa usuario / fecha.
  const fromApi = (u) => ({
    id: u.id_usuario,
    nombre: u.nombre,
    usuario: u.nombre_usuario,
    rol: u.rol,
    activo: u.activo,
    fecha: u.fecha_creacion,
  });

  async function load() {
    try {
      users = (await api(`${API}/usuarios`)).map(fromApi);
      render();
    } catch (error) {
      toast("No se cargaron los usuarios", error.message, "error");
    }
  }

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
      roleBadge.textContent = roles[user.rol]?.nombre || user.rol;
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
      (user) => user.rol !== "dueno",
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
    el("changePasswordOption").hidden = !user;
    setPasswordField(!user);
    setModal(el("userModal"), true);
  }

  function setPasswordField(enabled) {
    const input = el("userPassword");
    input.value = "";
    input.type = "password";
    input.disabled = !enabled;
    input.required = enabled;
    el("userPasswordField").hidden = !enabled;
    el("showUserPassword").setAttribute("aria-label", "Mostrar contraseña");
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

  async function toggleUser(user) {
    const changes = { rol: user.rol, activo: !user.activo };
    if (removesLastOwner(user, changes)) {
      toast(
        "Conserva un propietario activo",
        "Habilita otro propietario antes de desactivar esta cuenta.",
        "error",
      );
      return;
    }
    try {
      await api(`${API}/usuarios/${user.id}`, {
        method: "PUT",
        body: { activo: changes.activo },
      });
    } catch (error) {
      toast("No se pudo cambiar", error.message, "error");
      return;
    }
    await load();
    restoreRowFocus(user.id, ".status-toggle");
    toast(changes.activo ? "Usuario activado" : "Usuario desactivado", user.nombre);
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
  el("changeUserPassword").addEventListener("change", (event) => {
    setPasswordField(event.currentTarget.checked);
    if (event.currentTarget.checked) el("userPassword").focus();
  });
  el("showUserPassword").addEventListener("click", (event) => {
    const input = el("userPassword");
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    event.currentTarget.setAttribute(
      "aria-label",
      visible ? "Ocultar contraseña" : "Mostrar contraseña",
    );
  });
  el("userForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = Number(el("userId").value);
    const user = users.find((item) => item.id === id);
    const changes = {
      nombre: el("fullName").value.trim(),
      usuario: el("userName").value.trim(),
      rol: el("userRole").value,
      activo: el("userActive").checked,
    };
    const cambiaClave = !user || el("changeUserPassword").checked;
    if (!changes.nombre || !changes.usuario) {
      toast("Completa los campos", "Indica el nombre y el usuario.", "error");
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
    const body = {
      nombre: changes.nombre,
      nombre_usuario: changes.usuario,
      rol: changes.rol,
    };
    if (cambiaClave) body.clave = el("userPassword").value;
    let perfil;
    try {
      if (user) {
        perfil = await api(`${API}/usuarios/${id}`, {
          method: "PUT",
          body: { ...body, activo: changes.activo },
        });
      } else {
        perfil = await api(`${API}/usuarios`, { method: "POST", body });
      }
    } catch (error) {
      // Repetido, clave corta, no eres dueño... el mensaje viene del servicio.
      toast("No se guardó", error.message, "error");
      return;
    }

    el("userPassword").value = "";
    if (perfil.id_usuario === yo?.id_usuario && perfil.activo) guardar(perfil);
    setModal(el("userModal"), false);
    await load();
    if (id) restoreRowFocus(id, ".edit-user");
    toast("Usuario guardado", `El nombre para iniciar sesión es «${perfil.nombre_usuario}».`);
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
  if (yo?.rolClave !== "dueno") {
    el("newUserButton").disabled = true;
    toast("Solo lectura", "Solo el dueño puede crear o cambiar usuarios.", "error");
  }
  load();
})();
