using System.ComponentModel.DataAnnotations;

namespace Fiado.Api.Dtos;

// =====================================================================
// DTOs (Data Transfer Objects): la forma de los datos que ENTRAN y SALEN
// por la API en JSON. Se separan de las entidades para no exponer la base
// de datos tal cual y para validar la entrada con atributos.
// En JSON los nombres van en camelCase: IdUsuario -> "idUsuario".
// =====================================================================

// ------------------------------ ENTRADA ------------------------------

/// <summary>Datos para registrar un cliente (CU-F01). El límite NO se envía: se toma de la configuración.</summary>
public class RegistrarClienteDto
{
    /// <summary>Usuario (empleado o dueño) que registra al cliente.</summary>
    [Required(ErrorMessage = "idUsuario es obligatorio.")]
    public int? IdUsuario { get; set; }

    [Required(ErrorMessage = "El nombre del cliente es obligatorio.")]
    [StringLength(100, MinimumLength = 2, ErrorMessage = "El nombre debe tener entre 2 y 100 caracteres.")]
    public string Nombre { get; set; } = "";

    /// <summary>Opcional. Formato 000-0000000-0.</summary>
    [RegularExpression(@"^\d{3}-\d{7}-\d$", ErrorMessage = "La cédula debe tener el formato 000-0000000-0.")]
    public string? Cedula { get; set; }

    [StringLength(20)] public string? Telefono { get; set; }
    [StringLength(200)] public string? Direccion { get; set; }
}

/// <summary>Datos para editar un cliente. No cambia el límite (ver DefinirLimiteDto).</summary>
public class EditarClienteDto
{
    [Required(ErrorMessage = "idUsuario es obligatorio.")]
    public int? IdUsuario { get; set; }

    [Required(ErrorMessage = "El nombre del cliente es obligatorio.")]
    [StringLength(100, MinimumLength = 2, ErrorMessage = "El nombre debe tener entre 2 y 100 caracteres.")]
    public string Nombre { get; set; } = "";

    [RegularExpression(@"^\d{3}-\d{7}-\d$", ErrorMessage = "La cédula debe tener el formato 000-0000000-0.")]
    public string? Cedula { get; set; }

    [StringLength(20)] public string? Telefono { get; set; }
    [StringLength(200)] public string? Direccion { get; set; }

    /// <summary>false = cliente inactivo (no puede recibir fiado nuevo). Si no se envía, no cambia.</summary>
    public bool? Activo { get; set; }
}

/// <summary>Datos para cambiar el límite de crédito (CU-F05). Solo el dueño.</summary>
public class DefinirLimiteDto
{
    [Required(ErrorMessage = "idUsuario es obligatorio.")]
    public int? IdUsuario { get; set; }

    [Required(ErrorMessage = "El nuevo límite es obligatorio.")]
    [Range(0, 9999999999.99, ErrorMessage = "El límite no puede ser negativo.")]
    public decimal? NuevoLimite { get; set; }
}

/// <summary>Un producto dentro de una venta a fiado. El precio lo pone el servicio.</summary>
public class LineaVentaDto
{
    [Required(ErrorMessage = "idProducto es obligatorio.")]
    public int? IdProducto { get; set; }

    [Range(1, 100000, ErrorMessage = "La cantidad debe ser al menos 1.")]
    public int Cantidad { get; set; }
}

/// <summary>Datos para fiar una venta (CU-F02).</summary>
public class FiarVentaDto
{
    [Required(ErrorMessage = "idUsuario es obligatorio.")]
    public int? IdUsuario { get; set; }

    [Required(ErrorMessage = "idCliente es obligatorio.")]
    public int? IdCliente { get; set; }

    [Required, MinLength(1, ErrorMessage = "La venta debe tener al menos un producto.")]
    public List<LineaVentaDto> Productos { get; set; } = new();

    /// <summary>
    /// Solo si la venta pasa el límite: id del DUEÑO que autoriza la excepción.
    /// Si no se envía y se pasa el límite, la venta se rechaza.
    /// </summary>
    public int? IdUsuarioAutoriza { get; set; }

    [StringLength(250)] public string? Nota { get; set; }
}

/// <summary>Datos para registrar un abono (CU-F03).</summary>
public class RegistrarAbonoDto
{
    [Required(ErrorMessage = "idUsuario es obligatorio.")]
    public int? IdUsuario { get; set; }

    [Required(ErrorMessage = "idCliente es obligatorio.")]
    public int? IdCliente { get; set; }

    [Required(ErrorMessage = "El monto es obligatorio.")]
    public decimal? Monto { get; set; }

    [StringLength(250)] public string? Nota { get; set; }
}

// ------------------------------ SALIDA -------------------------------

/// <summary>Cliente con su situación de crédito calculada.</summary>
public class ClienteDto
{
    public int IdCliente { get; set; }
    public string Nombre { get; set; } = "";
    public string? Cedula { get; set; }
    public string? Telefono { get; set; }
    public string? Direccion { get; set; }
    public bool Activo { get; set; }
    public DateTime FechaRegistro { get; set; }
    public decimal LimiteCredito { get; set; }
    public decimal Saldo { get; set; }
    /// <summary>Cuánto más se le puede fiar: límite - saldo (nunca menor que 0).</summary>
    public decimal Disponible { get; set; }
}

/// <summary>Respuesta al cambiar el límite.</summary>
public class ResultadoLimiteDto
{
    public int IdCliente { get; set; }
    public decimal LimiteAnterior { get; set; }
    public decimal LimiteNuevo { get; set; }
    public decimal Saldo { get; set; }
    public decimal Disponible { get; set; }
    /// <summary>Aviso si el nuevo límite queda por debajo del saldo.</summary>
    public string? Aviso { get; set; }
}

/// <summary>Una línea de la venta ya registrada.</summary>
public class LineaVentaResultadoDto
{
    public int IdProducto { get; set; }
    public string Producto { get; set; } = "";
    public int Cantidad { get; set; }
    public decimal PrecioUnitario { get; set; }
    public decimal Subtotal { get; set; }
}

/// <summary>Respuesta al fiar una venta.</summary>
public class ResultadoFiadoDto
{
    public int IdVenta { get; set; }
    public int IdCliente { get; set; }
    public string Cliente { get; set; } = "";
    public DateTime Fecha { get; set; }
    public decimal Total { get; set; }
    public decimal SaldoAnterior { get; set; }
    public decimal SaldoNuevo { get; set; }
    public decimal LimiteCredito { get; set; }
    public decimal Disponible { get; set; }
    public bool ExcedeLimite { get; set; }
    public int? AutorizadaPor { get; set; }
    /// <summary>Aviso para el cajero (por ejemplo, cliente con atraso).</summary>
    public string? Aviso { get; set; }
    public List<LineaVentaResultadoDto> Productos { get; set; } = new();
}

/// <summary>Respuesta al registrar un abono.</summary>
public class ResultadoAbonoDto
{
    public int IdAbono { get; set; }
    public int IdCliente { get; set; }
    public string Cliente { get; set; } = "";
    public DateTime Fecha { get; set; }
    public decimal SaldoAnterior { get; set; }
    public decimal Monto { get; set; }
    public decimal SaldoNuevo { get; set; }
    /// <summary>true si el abono dejó el saldo en 0.</summary>
    public bool CuentaSaldada { get; set; }
}

/// <summary>Un movimiento del historial: un fiado (suma) o un abono (resta).</summary>
public class MovimientoDto
{
    public DateTime Fecha { get; set; }
    /// <summary>"fiado" o "abono".</summary>
    public string Tipo { get; set; } = "";
    /// <summary>id_venta si es fiado; id_abono si es abono.</summary>
    public int IdReferencia { get; set; }
    public string Descripcion { get; set; } = "";
    public decimal Monto { get; set; }
    /// <summary>Saldo del cliente justo después de este movimiento.</summary>
    public decimal SaldoDespues { get; set; }
}

/// <summary>Estado de cuenta completo de un cliente (CU-F04).</summary>
public class EstadoCuentaDto
{
    public ClienteDto Cliente { get; set; } = new();
    public decimal TotalFiado { get; set; }
    public decimal TotalAbonado { get; set; }
    public bool ExcedeLimite { get; set; }
    public bool EnAtraso { get; set; }
    /// <summary>Días desde la fecha de referencia (último abono o primer fiado pendiente).</summary>
    public int? DiasSinPagar { get; set; }
    public DateTime? FechaReferencia { get; set; }
    public int DiasParaAtraso { get; set; }
    public List<MovimientoDto> Movimientos { get; set; } = new();
}

/// <summary>Un cliente atrasado con su recordatorio listo para enviar.</summary>
public class ClienteAtrasadoDto
{
    public int IdCliente { get; set; }
    public string Nombre { get; set; } = "";
    public string? Telefono { get; set; }
    public decimal Saldo { get; set; }
    public DateTime FechaReferencia { get; set; }
    public int DiasSinPagar { get; set; }
    /// <summary>Texto para enviar por WhatsApp o leer por teléfono.</summary>
    public string MensajeRecordatorio { get; set; } = "";
}

/// <summary>Listado de clientes con atraso (CU-F06).</summary>
public class ReporteAtrasosDto
{
    public int DiasParaAtraso { get; set; }
    public int CantidadAtrasados { get; set; }
    public decimal TotalEnAtraso { get; set; }
    public decimal TotalEnLaCalle { get; set; }
    public List<ClienteAtrasadoDto> Clientes { get; set; } = new();
}

/// <summary>Saldo total fiado en la calle.</summary>
public class SaldoEnLaCalleDto
{
    public decimal TotalEnLaCalle { get; set; }
    public int ClientesConSaldo { get; set; }
    public DateTime FechaConsulta { get; set; }
}

/// <summary>Formato de todos los errores de reglas de negocio.</summary>
public class ErrorDto
{
    /// <summary>Código estable para que el front decida qué hacer (ej. LIMITE_EXCEDIDO).</summary>
    public string Codigo { get; set; } = "";
    public string Mensaje { get; set; } = "";
}
