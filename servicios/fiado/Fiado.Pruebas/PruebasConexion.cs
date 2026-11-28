using Fiado.Api.Datos;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;

namespace Fiado.Pruebas;

/// <summary>Pruebas de la validación de DATABASE_URL (cadena ADO.NET de SQL Server).</summary>
public class PruebasConexion
{
    // Valor FALSO con el formato que entrega Azure.
    private const string CadenaAzureFalsa =
        "Server=tcp:colmado-ejemplo.database.windows.net,1433;Initial Catalog=colmado;" +
        "Persist Security Info=False;User ID=usuario_ejemplo;Password=clave_falsa;" +
        "MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30;";

    [Fact]
    public void CadenaDeAzure_SeAcepta_YExigeCifrado()
    {
        var b = new SqlConnectionStringBuilder(ConexionBaseDatos.PrepararCadena(CadenaAzureFalsa));

        Assert.Equal("tcp:colmado-ejemplo.database.windows.net,1433", b.DataSource);
        Assert.Equal("colmado", b.InitialCatalog);
        Assert.Equal("usuario_ejemplo", b.UserID);
        Assert.Equal(SqlConnectionEncryptOption.Mandatory, b.Encrypt);
        Assert.False(b.TrustServerCertificate);
        Assert.Equal(60, b.ConnectTimeout);   // espera a que Azure despierte
    }

    [Fact]
    public void ServidorRemoto_SinCifrar_SeFuerzaElCifrado()
    {
        var b = new SqlConnectionStringBuilder(ConexionBaseDatos.PrepararCadena(
            "Server=tcp:otro.database.windows.net,1433;Initial Catalog=colmado;User ID=u;Password=c;Encrypt=False;TrustServerCertificate=True;"));

        Assert.Equal(SqlConnectionEncryptOption.Mandatory, b.Encrypt);
        Assert.False(b.TrustServerCertificate);   // fuera de la PC no se confía a ciegas
    }

    [Fact]
    public void ServidorLocalDeDocker_ConfiaEnSuCertificado()
    {
        var b = new SqlConnectionStringBuilder(ConexionBaseDatos.PrepararCadena(
            "Server=localhost,1433;Initial Catalog=colmado;User ID=sa;Password=clave_local;"));

        Assert.True(b.TrustServerCertificate);
    }

    [Fact]
    public void ConexionDePostgres_DaErrorClaro()
    {
        var error = Assert.Throws<InvalidOperationException>(() =>
            ConexionBaseDatos.PrepararCadena("postgresql://u:c@host/colmado?sslmode=require"));
        Assert.Contains("SQL Server", error.Message);
    }

    [Fact]
    public void ModeloEF_ConSqlServer_UsaLosTiposDelEsquema()
    {
        // No se conecta: solo pide a EF el CREATE TABLE que generaría, para revisar los tipos.
        var opciones = new DbContextOptionsBuilder<ColmadoContext>()
            .UseSqlServer("Server=localhost;Initial Catalog=colmado;Integrated Security=True;")
            .Options;
        using var db = new ColmadoContext(opciones);

        var script = db.Database.GenerateCreateScript();

        Assert.Contains("[limite_credito] decimal(12,2)", script);
        Assert.Contains("[fecha] datetime2", script);
        Assert.Contains("CREATE TABLE [detalle_venta]", script);
    }

    [Fact]
    public void CadenaSinBaseDeDatos_DaErrorClaro()
    {
        var error = Assert.Throws<InvalidOperationException>(() =>
            ConexionBaseDatos.PrepararCadena("Server=tcp:x.database.windows.net,1433;User ID=u;Password=c;"));
        Assert.Contains("Initial Catalog", error.Message);
    }
}
