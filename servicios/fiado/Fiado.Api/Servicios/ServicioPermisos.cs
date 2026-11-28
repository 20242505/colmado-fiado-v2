using Fiado.Api.Datos;
using Fiado.Api.Modelos;
using Microsoft.EntityFrameworkCore;

namespace Fiado.Api.Servicios;

/// <summary>
/// Verifica quién hace cada operación y si tiene permiso (regla R7).
///
/// Mientras no exista el servicio de login, cada petición trae el id del
/// usuario (idUsuario). Aquí se valida que exista, esté activo y, cuando
/// hace falta, que sea dueño. Ver decisión D4 en docs/reglas_fiado.md.
/// </summary>
public class ServicioPermisos
{
    private readonly ColmadoContext _db;

    public ServicioPermisos(ColmadoContext db) => _db = db;

    /// <summary>Devuelve el usuario si existe y está activo; si no, lanza error.</summary>
    public async Task<Usuario> ObtenerUsuarioActivoAsync(int idUsuario)
    {
        var usuario = await _db.Usuarios.Include(u => u.Rol)
                                        .FirstOrDefaultAsync(u => u.IdUsuario == idUsuario);
        if (usuario is null)
            throw ReglaNegocioException.NoEncontrado($"No existe el usuario {idUsuario}.");
        if (!usuario.Activo)
            throw ReglaNegocioException.PermisoDenegado($"El usuario {usuario.Nombre} está inactivo.");
        return usuario;
    }

    /// <summary>true si el usuario tiene el rol 'dueno'.</summary>
    public static bool EsDueno(Usuario usuario) => usuario.Rol?.Nombre == Rol.Dueno;

    /// <summary>Exige que el usuario sea dueño; si no, lanza PERMISO_DENEGADO.</summary>
    public async Task<Usuario> ExigirDuenoAsync(int idUsuario, string accion)
    {
        var usuario = await ObtenerUsuarioActivoAsync(idUsuario);
        if (!EsDueno(usuario))
            throw ReglaNegocioException.PermisoDenegado($"Solo el dueño puede {accion}.");
        return usuario;
    }
}
