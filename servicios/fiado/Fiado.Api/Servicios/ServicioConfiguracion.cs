using System.Globalization;
using Fiado.Api.Datos;

namespace Fiado.Api.Servicios;

/// <summary>
/// Lee los valores configurables de la tabla configuracion (regla R8).
/// Así el límite inicial y los días de atraso no están fijos en el código.
/// </summary>
public class ServicioConfiguracion
{
    // Claves tal como están guardadas en la tabla configuracion.
    public const string ClaveLimiteInicial = "limite_credito_inicial";
    public const string ClaveDiasAtraso = "dias_para_atraso";

    private readonly ColmadoContext _db;

    public ServicioConfiguracion(ColmadoContext db) => _db = db;

    /// <summary>Límite de crédito con que empieza un cliente nuevo (R2).</summary>
    public async Task<decimal> ObtenerLimiteInicialAsync()
    {
        var texto = await LeerAsync(ClaveLimiteInicial);
        // InvariantCulture: el valor se guarda con punto decimal ("1000.00").
        return decimal.Parse(texto, CultureInfo.InvariantCulture);
    }

    /// <summary>N: días sin abonar para considerar a un cliente atrasado (R6).</summary>
    public async Task<int> ObtenerDiasParaAtrasoAsync()
    {
        var texto = await LeerAsync(ClaveDiasAtraso);
        return int.Parse(texto, CultureInfo.InvariantCulture);
    }

    private async Task<string> LeerAsync(string clave)
    {
        var fila = await _db.Configuracion.FindAsync(clave);
        if (fila is null)
            throw new InvalidOperationException(
                $"Falta el valor '{clave}' en la tabla configuracion. Cargue db/seed.sql o insértelo.");
        return fila.Valor;
    }
}
