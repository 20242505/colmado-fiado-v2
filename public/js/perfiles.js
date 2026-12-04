(() => {
  const roles = {
    dueno: { nombre: "Propietario", inicio: "panel.html" },
    empleado: { nombre: "Caja", inicio: "venta_caja.html" },
    inventario: { nombre: "Inventario", inicio: "inventario.html" },
  };
  const clave = "colmado_sesion";
  const guardar = (perfil) => {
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
  window.ColmadoPerfiles = { roles, clave, guardar };
})();
