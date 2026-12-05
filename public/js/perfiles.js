(() => {
  const roles = {
    dueno: { nombre: "Propietario", inicio: "panel.html" },
    empleado: { nombre: "Caja", inicio: "venta_caja.html" },
    inventario: { nombre: "Inventario", inicio: "inventario.html" },
  };
  const clave = "colmado_sesion";
  const claveRecordada = "colmado_usuario";
  const guardar = (perfil) => {
    try {
      const anterior = JSON.parse(sessionStorage.getItem(clave));
      if (anterior?.id_usuario === perfil.id_usuario && anterior.nombre_usuario !== perfil.nombre_usuario) {
        const recordado = localStorage.getItem(claveRecordada);
        if (recordado && recordado.toLowerCase() === anterior.nombre_usuario?.toLowerCase()) {
          localStorage.setItem(claveRecordada, perfil.nombre_usuario);
        }
      }
    } catch {
      // El nombre recordado es opcional si el navegador impide acceder a su almacenamiento.
    }
    const sesion = {
      id_usuario: perfil.id_usuario,
      nombre: perfil.nombre,
      nombre_usuario: perfil.nombre_usuario,
      rolClave: perfil.rol,
      rol: roles[perfil.rol]?.nombre || perfil.rol,
    };
    sessionStorage.setItem(clave, JSON.stringify(sesion));
    return sesion;
  };
  window.ColmadoPerfiles = { roles, clave, claveRecordada, guardar };
})();
