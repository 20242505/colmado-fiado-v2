using Fiado.Api.Datos;
using Fiado.Api.Dtos;
using Fiado.Api.Modelos;
using Microsoft.EntityFrameworkCore;

namespace Fiado.Api.Servicios;

/// <summary>
/// Clientes de fiado: registrar (CU-F01), editar, buscar y definir límite (CU-F05).
/// </summary>
public class ServicioClientes
{
    private readonly ColmadoContext _db;
    private readonly ServicioConfiguracion _configuracion;
    private readonly ServicioPermisos _permisos;
    private readonly ServicioFiado _fiado;

    public ServicioClientes(ColmadoContext db, ServicioConfiguracion configuracion,
                            ServicioPermisos permisos, ServicioFiado fiado)
    {
        _db = db;
        _configuracion = configuracion;
        _permisos = permisos;
        _fiado = fiado;
    }

    /// <summary>Lista clientes; si viene "buscar", filtra por nombre, teléfono o cédula.</summary>
    public async Task<List<ClienteDto>> ListarAsync(string? buscar)
    {
        var consulta = _db.Clientes.AsQueryable();
        if (!string.IsNullOrWhiteSpace(buscar))
        {
            var texto = buscar.Trim().ToLower();
            consulta = _db.Database.IsRelational()
                // En SQL Server, sin distinguir mayúsculas ni tildes: "maria" encuentra "María".
                ? consulta.Where(c => EF.Functions.Collate(c.Nombre, "Latin1_General_CI_AI").Contains(texto)
                                   || (c.Telefono != null && c.Telefono.Contains(texto))
                                   || (c.Cedula != null && c.Cedula.Contains(texto)))
                : consulta.Where(c => c.Nombre.ToLower().Contains(texto)
                                   || (c.Telefono != null && c.Telefono.Contains(texto))
                                   || (c.Cedula != null && c.Cedula.Contains(texto)));
        }

        var clientes = await consulta.OrderBy(c => c.Nombre).ToListAsync();
        var saldos = await _fiado.CalcularSaldosAsync();
        return clientes.Select(c => ServicioFiado.CrearClienteDto(c, saldos.GetValueOrDefault(c.IdCliente)))
                       .ToList();
    }

    /// <summary>Un cliente con su saldo.</summary>
    public async Task<ClienteDto> ObtenerAsync(int idCliente)
    {
        var cliente = await BuscarClienteAsync(idCliente);
        return ServicioFiado.CrearClienteDto(cliente, await _fiado.CalcularSaldoAsync(idCliente));
    }

    /// <summary>CU-F01: registra un cliente con el límite inicial configurado (R2, D12).</summary>
    public async Task<ClienteDto> RegistrarAsync(RegistrarClienteDto datos)
    {
        await _permisos.ObtenerUsuarioActivoAsync(datos.IdUsuario!.Value);
        await ValidarCedulaUnicaAsync(datos.Cedula, idClienteActual: null);

        var cliente = new Cliente
        {
            Nombre = datos.Nombre.Trim(),
            Cedula = Limpiar(datos.Cedula),
            Telefono = Limpiar(datos.Telefono),
            Direccion = Limpiar(datos.Direccion),
            LimiteCredito = await _configuracion.ObtenerLimiteInicialAsync(),
            Activo = true,
            FechaRegistro = DateTime.UtcNow
        };
        _db.Clientes.Add(cliente);
        await _db.SaveChangesAsync();

        return ServicioFiado.CrearClienteDto(cliente, saldo: 0);
    }

    /// <summary>Edita datos del cliente. No cambia el límite (D12).</summary>
    public async Task<ClienteDto> EditarAsync(int idCliente, EditarClienteDto datos)
    {
        await _permisos.ObtenerUsuarioActivoAsync(datos.IdUsuario!.Value);
        var cliente = await BuscarClienteAsync(idCliente);
        await ValidarCedulaUnicaAsync(datos.Cedula, idClienteActual: idCliente);

        cliente.Nombre = datos.Nombre.Trim();
        cliente.Cedula = Limpiar(datos.Cedula);
        cliente.Telefono = Limpiar(datos.Telefono);
        cliente.Direccion = Limpiar(datos.Direccion);
        if (datos.Activo is not null) cliente.Activo = datos.Activo.Value;
        await _db.SaveChangesAsync();

        return ServicioFiado.CrearClienteDto(cliente, await _fiado.CalcularSaldoAsync(idCliente));
    }

    /// <summary>CU-F05: cambia el límite de crédito. Solo el dueño (R7).</summary>
    public async Task<ResultadoLimiteDto> DefinirLimiteAsync(int idCliente, DefinirLimiteDto datos)
    {
        await _permisos.ExigirDuenoAsync(datos.IdUsuario!.Value, "cambiar el límite de crédito");
        var cliente = await BuscarClienteAsync(idCliente);

        var nuevoLimite = datos.NuevoLimite!.Value;
        if (nuevoLimite < 0)
            throw ReglaNegocioException.DatosInvalidos("El límite no puede ser negativo.");
        if (decimal.Round(nuevoLimite, 2) != nuevoLimite)
            throw ReglaNegocioException.DatosInvalidos("El límite no puede tener más de 2 decimales.");

        var limiteAnterior = cliente.LimiteCredito;
        cliente.LimiteCredito = nuevoLimite;
        await _db.SaveChangesAsync();

        var saldo = await _fiado.CalcularSaldoAsync(idCliente);
        return new ResultadoLimiteDto
        {
            IdCliente = idCliente,
            LimiteAnterior = limiteAnterior,
            LimiteNuevo = nuevoLimite,
            Saldo = saldo,
            Disponible = Math.Max(0, nuevoLimite - saldo),
            // D14: se permite, pero se avisa.
            Aviso = saldo > nuevoLimite
                ? $"El cliente debe {Formato.Dinero(saldo)}, más que su nuevo límite; no podrá fiar hasta que abone."
                : null
        };
    }

    // ---------------------------- ayudantes ----------------------------

    private async Task<Cliente> BuscarClienteAsync(int idCliente) =>
        await _db.Clientes.FindAsync(idCliente)
        ?? throw ReglaNegocioException.NoEncontrado($"No existe el cliente {idCliente}.");

    /// <summary>La cédula es opcional, pero si viene no puede repetirse (D15).</summary>
    private async Task ValidarCedulaUnicaAsync(string? cedula, int? idClienteActual)
    {
        cedula = Limpiar(cedula);
        if (cedula is null) return;

        var otro = await _db.Clientes.FirstOrDefaultAsync(c => c.Cedula == cedula && c.IdCliente != idClienteActual);
        if (otro is not null)
            throw new ReglaNegocioException(CodigosError.DatosInvalidos,
                $"Ya existe un cliente con esa cédula: {otro.Nombre}.", 409);
    }

    /// <summary>Convierte texto vacío en null y quita espacios sobrantes.</summary>
    private static string? Limpiar(string? texto) => string.IsNullOrWhiteSpace(texto) ? null : texto.Trim();
}
