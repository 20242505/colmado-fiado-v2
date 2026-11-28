using Fiado.Api.Dtos;
using Fiado.Api.Servicios;
using Microsoft.AspNetCore.Mvc;

namespace Fiado.Api.Controladores;

/// <summary>
/// Rutas de clientes: registrar, editar, buscar, límite, estado de cuenta y atrasados.
/// El controlador solo recibe la petición y llama al servicio; la lógica está en Servicios/.
/// </summary>
[ApiController]
[Route("api/clientes")]
[Produces("application/json")]
public class ClientesController : ControllerBase
{
    private readonly ServicioClientes _clientes;
    private readonly ServicioFiado _fiado;

    public ClientesController(ServicioClientes clientes, ServicioFiado fiado)
    {
        _clientes = clientes;
        _fiado = fiado;
    }

    /// <summary>Lista clientes con su saldo. Filtro opcional por nombre, teléfono o cédula.</summary>
    [HttpGet]
    public async Task<ActionResult<List<ClienteDto>>> Listar([FromQuery] string? buscar) =>
        Ok(await _clientes.ListarAsync(buscar));

    /// <summary>Un cliente con su saldo, límite y disponible.</summary>
    [HttpGet("{id:int}")]
    [ProducesResponseType(typeof(ErrorDto), 404)]
    public async Task<ActionResult<ClienteDto>> Obtener(int id) =>
        Ok(await _clientes.ObtenerAsync(id));

    /// <summary>CU-F01 Registrar cliente. Empieza con el límite inicial configurado.</summary>
    [HttpPost]
    [ProducesResponseType(typeof(ClienteDto), 201)]
    [ProducesResponseType(typeof(ErrorDto), 409)]
    public async Task<ActionResult<ClienteDto>> Registrar(RegistrarClienteDto datos)
    {
        var cliente = await _clientes.RegistrarAsync(datos);
        return CreatedAtAction(nameof(Obtener), new { id = cliente.IdCliente }, cliente);
    }

    /// <summary>Editar datos del cliente (no cambia el límite).</summary>
    [HttpPut("{id:int}")]
    [ProducesResponseType(typeof(ErrorDto), 404)]
    public async Task<ActionResult<ClienteDto>> Editar(int id, EditarClienteDto datos) =>
        Ok(await _clientes.EditarAsync(id, datos));

    /// <summary>CU-F05 Definir límite de crédito. Solo el dueño.</summary>
    [HttpPut("{id:int}/limite")]
    [ProducesResponseType(typeof(ErrorDto), 403)]
    public async Task<ActionResult<ResultadoLimiteDto>> DefinirLimite(int id, DefinirLimiteDto datos) =>
        Ok(await _clientes.DefinirLimiteAsync(id, datos));

    /// <summary>CU-F04 Estado de cuenta: saldo, límite, atraso e historial de movimientos.</summary>
    [HttpGet("{id:int}/estado-cuenta")]
    [ProducesResponseType(typeof(ErrorDto), 404)]
    public async Task<ActionResult<EstadoCuentaDto>> EstadoCuenta(int id) =>
        Ok(await _fiado.ObtenerEstadoCuentaAsync(id));

    /// <summary>CU-F06 Clientes con atraso, con el texto del recordatorio listo.</summary>
    [HttpGet("atrasados")]
    public async Task<ActionResult<ReporteAtrasosDto>> Atrasados() =>
        Ok(await _fiado.ListarAtrasadosAsync());
}
