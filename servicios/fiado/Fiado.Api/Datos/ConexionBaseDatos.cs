using Microsoft.Data.SqlClient;

namespace Fiado.Api.Datos;

/// <summary>
/// Obtiene la conexión a SQL Server (Azure SQL) desde la variable de entorno DATABASE_URL.
///
/// La cadena NUNCA va escrita en el código ni en appsettings.json: cada
/// integrante la define en su computadora (variable de entorno o archivo .env
/// en la raíz del repositorio, que git no sube).
///
/// Azure entrega la conexión en formato ADO.NET (clave=valor):
///   Server=tcp:servidor.database.windows.net,1433;Initial Catalog=colmado;
///   User ID=usuario;Password=...;Encrypt=True;TrustServerCertificate=False;...
/// Esta clase la valida y se asegura de que la conexión vaya CIFRADA.
/// </summary>
public static class ConexionBaseDatos
{
    public const string NombreVariable = "DATABASE_URL";

    /// <summary>
    /// Lee DATABASE_URL del entorno; si no está, la busca en un archivo .env
    /// subiendo carpetas desde donde se ejecuta el servicio. Si no la encuentra,
    /// lanza un error con instrucciones en español.
    /// </summary>
    public static string ObtenerCadenaSqlServer()
    {
        var valor = Environment.GetEnvironmentVariable(NombreVariable);
        if (string.IsNullOrWhiteSpace(valor))
            valor = BuscarEnArchivoEnv(Directory.GetCurrentDirectory());

        if (string.IsNullOrWhiteSpace(valor))
            throw new InvalidOperationException(
                $"Falta la variable de entorno {NombreVariable} con la conexión a SQL Server (Azure SQL).\n" +
                "Defínala de una de estas formas y vuelva a arrancar el servicio:\n" +
                "  1) Copie .env.example como .env en la raíz del repositorio y ponga la cadena ADO.NET real de Azure.\n" +
                "  2) Windows (PowerShell):  $env:DATABASE_URL = \"Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;\"\n" +
                "  3) Mac/Linux:             export DATABASE_URL=\"Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;\"\n" +
                "Vea docs/guia_equipo.md, paso 4.");

        return PrepararCadena(valor);
    }

    /// <summary>
    /// Valida la cadena ADO.NET y exige cifrado (Encrypt=True y certificado verificado).
    /// Única excepción: un SQL Server local (localhost, ".", "(localdb)" o el de Docker),
    /// que no tiene certificado válido; ahí se acepta TrustServerCertificate=True.
    /// </summary>
    public static string PrepararCadena(string valor)
    {
        valor = valor.Trim();
        if (valor.StartsWith("postgres", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException(
                $"{NombreVariable} tiene una conexión de PostgreSQL. El proyecto ahora usa SQL Server: " +
                "copie la cadena ADO.NET de Azure (Server=tcp:...;Initial Catalog=...;...).");

        SqlConnectionStringBuilder cadena;
        try
        {
            cadena = new SqlConnectionStringBuilder(valor);
        }
        catch (ArgumentException)
        {
            throw new InvalidOperationException(
                $"{NombreVariable} no tiene el formato correcto. Debe ser como: " +
                "Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;");
        }

        if (string.IsNullOrWhiteSpace(cadena.DataSource) || string.IsNullOrWhiteSpace(cadena.InitialCatalog))
            throw new InvalidOperationException(
                $"{NombreVariable} debe incluir el servidor (Server=...) y la base de datos (Initial Catalog=...).");

        if (EsServidorLocal(cadena.DataSource))
        {
            // Local: cifrado opcional y se confía en el certificado autofirmado.
            cadena.TrustServerCertificate = true;
        }
        else
        {
            // Nube: cifrado obligatorio y certificado verificado, diga lo que diga la cadena.
            cadena.Encrypt = SqlConnectionEncryptOption.Mandatory;
            cadena.TrustServerCertificate = false;
        }

        // Azure SQL gratis se pausa sin uso; despertarla puede tardar. Se espera hasta 60 s.
        if (cadena.ConnectTimeout < 60) cadena.ConnectTimeout = 60;

        return cadena.ConnectionString;
    }

    /// <summary>true si el servidor está en la misma computadora (Docker o SQL Server Express).</summary>
    public static bool EsServidorLocal(string servidor)
    {
        // Quita el prefijo "tcp:" y el puerto o instancia: "tcp:localhost,1433" -> "localhost".
        var nombre = servidor.Trim();
        if (nombre.StartsWith("tcp:", StringComparison.OrdinalIgnoreCase)) nombre = nombre[4..];
        nombre = nombre.Split(',', '\\')[0].Trim().ToLowerInvariant();
        return nombre is "localhost" or "127.0.0.1" or "." or "(local)" or "(localdb)";
    }

    /// <summary>Busca una línea DATABASE_URL=... en el archivo .env más cercano hacia arriba.</summary>
    private static string? BuscarEnArchivoEnv(string carpetaInicial)
    {
        for (var carpeta = new DirectoryInfo(carpetaInicial); carpeta is not null; carpeta = carpeta.Parent)
        {
            var archivo = Path.Combine(carpeta.FullName, ".env");
            if (!File.Exists(archivo)) continue;

            foreach (var linea in File.ReadAllLines(archivo))
            {
                var texto = linea.Trim();
                if (texto.StartsWith(NombreVariable + "="))
                    return texto[(NombreVariable.Length + 1)..].Trim().Trim('"', '\'');
            }
            return null;   // se encontró un .env pero sin DATABASE_URL
        }
        return null;
    }
}
