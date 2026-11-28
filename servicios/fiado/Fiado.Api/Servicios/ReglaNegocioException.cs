using System.Globalization;

namespace Fiado.Api.Servicios;

/// <summary>
/// Error que se lanza cuando una regla de negocio no se cumple
/// (límite excedido, abono inválido, permiso denegado...).
/// Lleva un código estable y el estado HTTP con que debe responder la API.
/// El filtro FiltroErrores lo convierte en una respuesta JSON.
/// </summary>
public class ReglaNegocioException : Exception
{
    public string Codigo { get; }
    public int EstadoHttp { get; }

    public ReglaNegocioException(string codigo, string mensaje, int estadoHttp = 400) : base(mensaje)
    {
        Codigo = codigo;
        EstadoHttp = estadoHttp;
    }

    // Atajos para los casos más comunes (hacen el código de los servicios más legible).
    public static ReglaNegocioException NoEncontrado(string mensaje) => new("NO_ENCONTRADO", mensaje, 404);
    public static ReglaNegocioException PermisoDenegado(string mensaje) => new("PERMISO_DENEGADO", mensaje, 403);
    public static ReglaNegocioException DatosInvalidos(string mensaje) => new("DATOS_INVALIDOS", mensaje, 400);
}

/// <summary>Códigos de error que el front puede revisar.</summary>
public static class CodigosError
{
    public const string LimiteExcedido = "LIMITE_EXCEDIDO";
    public const string AutorizacionInvalida = "AUTORIZACION_INVALIDA";
    public const string PermisoDenegado = "PERMISO_DENEGADO";
    public const string ClienteInactivo = "CLIENTE_INACTIVO";
    public const string SinExistencia = "SIN_EXISTENCIA";
    public const string AbonoInvalido = "ABONO_INVALIDO";
    public const string DatosInvalidos = "DATOS_INVALIDOS";
    public const string NoEncontrado = "NO_ENCONTRADO";
}

/// <summary>Formato de dinero dominicano para los mensajes: RD$1,250.00</summary>
public static class Formato
{
    public static string Dinero(decimal monto) => "RD$" + monto.ToString("N2", CultureInfo.InvariantCulture);
}
