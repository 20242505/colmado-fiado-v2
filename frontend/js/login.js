/* Responsable: Pedro Eusebio. Inicio de sesión contra el servicio de usuarios (puerto 5003). */
(() => {
  "use strict";

  const LOGIN_URL = "http://localhost:5003/auth/login";
  const form = document.getElementById("loginForm");
  const username = document.getElementById("username");
  const password = document.getElementById("password");
  const remember = document.getElementById("remember");
  const alertBox = document.getElementById("loginAlert");
  const alertText = document.getElementById("loginAlertText");
  const submit = form.querySelector('button[type="submit"]');
  const rememberKey = "colmado_usuario";
  const roles = { dueno: "Propietario", empleado: "Empleado" };

  const showError = (message) => {
    alertText.textContent = message;
    alertBox.hidden = false;
  };

  try {
    username.value = localStorage.getItem(rememberKey) || "";
    remember.checked = username.value !== "";
  } catch {
    remember.disabled = true;
  }

  if (location.protocol === "file:") {
    showError(
      'Esta página se abrió con doble clic (file://) y así no funciona. Ábrela con Live Server ' +
        '(clic derecho → "Open with Live Server").',
    );
  }

  document
    .getElementById("togglePassword")
    .addEventListener("click", (event) => {
      const visible = password.type === "password";
      password.type = visible ? "text" : "password";
      event.currentTarget.setAttribute(
        "aria-label",
        visible ? "Ocultar contraseña" : "Mostrar contraseña",
      );
    });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    alertBox.hidden = true;
    submit.disabled = true;
    try {
      const response = await fetch(LOGIN_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nombre_usuario: username.value.trim(),
          clave: password.value,
        }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        showError(data?.mensaje || "No se pudo iniciar sesión.");
        password.focus();
        return;
      }

      // La sesión vive mientras la pestaña esté abierta. El resto de pantallas
      // usan id_usuario para decir quién hace cada operación.
      sessionStorage.setItem(
        "colmado_sesion",
        JSON.stringify({
          id_usuario: data.id_usuario,
          nombre: data.nombre,
          nombre_usuario: data.nombre_usuario,
          rolClave: data.rol,
          rol: roles[data.rol] || data.rol,
        }),
      );
      // Las pantallas de fiado (Ian) leen este valor para saber quién opera.
      localStorage.setItem("fiado_usuario", String(data.id_usuario));

      if (!remember.disabled) {
        if (remember.checked) localStorage.setItem(rememberKey, data.nombre_usuario);
        else localStorage.removeItem(rememberKey);
      }
      window.location.assign(data.rol === "dueno" ? "cierre_diario.html" : "venta_caja.html");
    } catch {
      showError("No se pudo conectar con el servicio de usuarios (puerto 5003). ¿Está encendido?");
    } finally {
      submit.disabled = false;
    }
  });
})();
