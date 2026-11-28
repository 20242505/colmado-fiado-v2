using Fiado.Api.Dtos;
using Fiado.Api.Servicios;
using Microsoft.AspNetCore.Mvc;

namespace Fiado.Api.Controladores;

/// <summary>
/// Rutas de movimientos de fiado: fiar una venta, registrar abono y total en la calle.
/// </summary>
[ApiController]
[Route("api/fiado")]
[Produces("application/json")]
public class FiadoController : ControllerBase
{
    private readonly ServicioFiado _fiado;

    public FiadoController(ServicioFiado fiado) => _fiado = fiado;

    /// <summary>
    /// CU-F02 Fiar una venta. Verifica existencia y límite de crédito.
    /// Si pasa el límite responde 409 LIMITE_EXCEDIDO, salvo que venga idUsuarioAutoriza de un dueño.
    /// </summary>
    [HttpPost("ventas")]
    [ProducesResponseType(typeof(ResultadoFiadoDto), 201)]
    [ProducesResponseType(typeof(ErrorDto), 409)]
    [ProducesResponseType(typeof(ErrorDto), 403)]
    public async Task<ActionResult<ResultadoFiadoDto>> FiarVenta(FiarVentaDto datos)
    {
        var resultado = await _fiado.FiarVentaAsync(datos);
        return StatusCode(201, resultado);
    }

    /// <summary>CU-F03 Registrar abono (parcial o total) al saldo general del cliente.</summary>
    [HttpPost("abonos")]
    [ProducesResponseType(typeof(ResultadoAbonoDto), 201)]
    [ProducesResponseType(typeof(ErrorDto), 400)]
    public async Task<ActionResult<ResultadoAbonoDto>> RegistrarAbono(RegistrarAbonoDto datos)
    {
        var resultado = await _fiado.RegistrarAbonoAsync(datos);
        return StatusCode(201, resultado);
    }

    /// <summary>Saldo total fiado en la calle (lo que deben todos los clientes).</summary>
    [HttpGet("saldo-en-la-calle")]
    public async Task<ActionResult<SaldoEnLaCalleDto>> SaldoEnLaCalle() =>
        Ok(await _fiado.ObtenerSaldoEnLaCalleAsync());
}
