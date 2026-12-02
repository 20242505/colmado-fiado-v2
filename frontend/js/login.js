/* Responsable: Pedro Eusebio. Acceso de demostración. */
(() => {
  "use strict";

  const form = document.getElementById("loginForm");
  const username = document.getElementById("username");
  const password = document.getElementById("password");
  const remember = document.getElementById("remember");
  const alertBox = document.getElementById("loginAlert");
  const demoLink = document.getElementById("demoLink");
  const rememberKey = "colmado_usuario_demo";
  const demoUser = "demo";
  const demoPassword = "colmado-demo";

  try {
    username.value = localStorage.getItem(rememberKey) || "";
    remember.checked = username.value !== "";
  } catch {
    remember.disabled = true;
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

  function startDemoSession() {
    try {
      sessionStorage.setItem(
        "colmado_sesion",
        JSON.stringify({
          nombre: "Pedro Eusebio",
          rol: "Propietario · demo",
        }),
      );
    } catch {
      // El inventario también funciona sin almacenamiento de sesión.
    }
  }

  demoLink.addEventListener("click", startDemoSession);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    alertBox.hidden = true;
    if (
      username.value.trim().toLowerCase() !== demoUser ||
      password.value !== demoPassword
    ) {
      alertBox.hidden = false;
      password.focus();
      return;
    }

    if (!remember.disabled) {
      try {
        if (remember.checked) localStorage.setItem(rememberKey, demoUser);
        else localStorage.removeItem(rememberKey);
      } catch {
        // Recordar el usuario es opcional.
      }
    }
    startDemoSession();
    window.location.assign(demoLink.href);
  });
})();
