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
  const { roles, guardar } = ColmadoPerfiles;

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

      guardar(data);

      if (!remember.disabled) {
        if (remember.checked) localStorage.setItem(rememberKey, data.nombre_usuario);
        else localStorage.removeItem(rememberKey);
      }
      window.location.assign(roles[data.rol]?.inicio || "login.html");
    } catch {
      showError("No se pudo conectar con el servicio de usuarios.");
    } finally {
      submit.disabled = false;
    }
  });
})();
