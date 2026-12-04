/* Responsable: Pedro Eusebio. Inicio de sesión contra la API del colmado. */
(() => {
  "use strict";

  const LOGIN_URL = "/api/auth/login";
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
    showError("Abre la aplicación desde la dirección del servidor.");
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

      // El servidor guarda la sesión en una cookie. Aquí solo queda el perfil de la pantalla.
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

      if (!remember.disabled) {
        if (remember.checked) localStorage.setItem(rememberKey, data.nombre_usuario);
        else localStorage.removeItem(rememberKey);
      }
      window.location.assign(data.rol === "dueno" ? "cierre_diario.html" : "venta_caja.html");
    } catch {
      showError("No se pudo conectar con el servicio de usuarios.");
    } finally {
      submit.disabled = false;
    }
  });
})();
