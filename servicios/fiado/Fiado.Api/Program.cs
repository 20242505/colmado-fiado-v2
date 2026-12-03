// =====================================================================
// Punto de entrada del servicio de fiado (ASP.NET Core Web API).
// Aquí se configuran: base de datos, servicios, CORS, Swagger y rutas.
// =====================================================================
using System.Reflection;
using Fiado.Api.Controladores;
using Fiado.Api.Datos;
using Fiado.Api.Dtos;
using Fiado.Api.Servicios;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

// 1. Base de datos SQL Server compartida (en Docker, ver docker-compose.yml).
//    La conexión sale de la variable DATABASE_URL (o del archivo .env).
//    Si falta, el servicio NO arranca y explica cómo definirla.
string cadenaConexion;
try
{
    cadenaConexion = ConexionBaseDatos.ObtenerCadenaSqlServer();
}
catch (InvalidOperationException error)
{
    Console.Error.WriteLine("\nERROR AL ARRANCAR EL SERVICIO DE FIADO\n" + error.Message + "\n");
    Environment.Exit(1);
    return;
}
builder.Services.AddDbContext<ColmadoContext>(opciones =>
    opciones.UseSqlServer(cadenaConexion,
        // Reintenta sola si el contenedor de SQL Server aún no acepta conexiones.
        sql => sql.EnableRetryOnFailure(maxRetryCount: 5)));

// 2. Servicios con la lógica de negocio (uno nuevo por cada petición HTTP).
builder.Services.AddScoped<ServicioConfiguracion>();
builder.Services.AddScoped<ServicioPermisos>();
builder.Services.AddScoped<ServicioFiado>();
builder.Services.AddScoped<ServicioClientes>();

// 3. Controladores + filtro que convierte errores de negocio en JSON.
builder.Services.AddControllers(opciones => opciones.Filters.Add<FiltroErrores>());

// 4. CORS: permite que las páginas del front, servidas por Live Server en el
//    puerto 5500, llamen a esta API (que corre en el puerto 5001).
builder.Services.AddCors(opciones =>
    opciones.AddPolicy("PermitirFront", politica =>
        politica.WithOrigins("http://localhost:5500", "http://127.0.0.1:5500")
                .AllowAnyHeader()
                .AllowAnyMethod()));

// 5. Swagger: documentación interactiva de los endpoints en /swagger.
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(opciones =>
{
    opciones.SwaggerDoc("v1", new()
    {
        Title = "Servicio de Fiado y Clientes - Sistema para colmados",
        Version = "v1",
        Description = "Saldos, límite de crédito, abonos y atrasos. Responsable: Eddian Hernández."
    });
    // Usa los comentarios /// del código como descripción de cada endpoint.
    var xml = Path.Combine(AppContext.BaseDirectory, $"{Assembly.GetExecutingAssembly().GetName().Name}.xml");
    if (File.Exists(xml)) opciones.IncludeXmlComments(xml);
});

var app = builder.Build();

// CORS va primero para que también las respuestas de error lleven sus cabeceras
// (si no, el navegador muestra "bloqueado por CORS" en vez del mensaje).
app.UseCors("PermitirFront");

// Cualquier error no previsto (no ReglaNegocioException) sale como {codigo, mensaje}:
// el detalle queda en la consola del servidor y el cliente no ve el stack trace.
app.UseExceptionHandler(errores => errores.Run(async contexto =>
{
    contexto.Response.StatusCode = StatusCodes.Status500InternalServerError;
    await contexto.Response.WriteAsJsonAsync(new ErrorDto
    {
        Codigo = "ERROR_INTERNO",
        Mensaje = "Ocurrió un error inesperado en el servicio de fiado."
    });
}));

// Swagger siempre activo para que el equipo vea y pruebe los endpoints.
app.UseSwagger();
app.UseSwaggerUI();

app.MapControllers();

// La raíz redirige a Swagger.
app.MapGet("/", () => Results.Redirect("/swagger")).ExcludeFromDescription();

app.Run();
