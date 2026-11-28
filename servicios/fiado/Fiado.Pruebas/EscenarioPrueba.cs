using Fiado.Api.Datos;
using Fiado.Api.Modelos;
using Fiado.Api.Servicios;
using Microsoft.EntityFrameworkCore;

namespace Fiado.Pruebas;

/// <summary>
/// Prepara una base de datos EN MEMORIA (no necesita SQL Server) con los
/// datos mínimos para probar la lógica de fiado: configuración, dueño,
/// empleado y dos productos. Cada prueba crea su propio escenario, así
/// ninguna prueba afecta a otra.
/// </summary>
public class EscenarioPrueba
{
    public const int IdDueno = 1;
    public const int IdEmpleado = 2;
    public const int IdArroz = 1;     // RD$40.00, 100 unidades
    public const int IdAceite = 2;    // RD$250.00, 10 unidades

    public const decimal LimiteInicial = 1000m;
    public const int DiasParaAtraso = 15;

    public ColmadoContext Db { get; }
    public ServicioFiado Fiado { get; }
    public ServicioClientes Clientes { get; }

    public EscenarioPrueba()
    {
        var opciones = new DbContextOptionsBuilder<ColmadoContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString())   // base nueva por prueba
            .Options;
        Db = new ColmadoContext(opciones);

        Db.Configuracion.AddRange(
            new Configuracion { Clave = ServicioConfiguracion.ClaveLimiteInicial, Valor = "1000.00" },
            new Configuracion { Clave = ServicioConfiguracion.ClaveDiasAtraso, Valor = "15" });

        Db.Roles.AddRange(
            new Rol { IdRol = 1, Nombre = Rol.Dueno },
            new Rol { IdRol = 2, Nombre = Rol.Empleado });

        Db.Usuarios.AddRange(
            new Usuario { IdUsuario = IdDueno, Nombre = "Rafael (dueño)", NombreUsuario = "rafael", IdRol = 1 },
            new Usuario { IdUsuario = IdEmpleado, Nombre = "Kelvin (empleado)", NombreUsuario = "kelvin", IdRol = 2 });

        Db.Productos.AddRange(
            new Producto { IdProducto = IdArroz, Codigo = "ARZ-001", Nombre = "Arroz 1 lb", PrecioVenta = 40m, PrecioCompra = 32m, Existencia = 100 },
            new Producto { IdProducto = IdAceite, Codigo = "ACE-001", Nombre = "Aceite 32 oz", PrecioVenta = 250m, PrecioCompra = 210m, Existencia = 10 });

        Db.SaveChanges();

        var configuracion = new ServicioConfiguracion(Db);
        var permisos = new ServicioPermisos(Db);
        Fiado = new ServicioFiado(Db, configuracion, permisos);
        Clientes = new ServicioClientes(Db, configuracion, permisos, Fiado);
    }

    /// <summary>Crea un cliente directo en la base con el límite indicado.</summary>
    public Cliente CrearCliente(string nombre, decimal limite)
    {
        var cliente = new Cliente { Nombre = nombre, LimiteCredito = limite };
        Db.Clientes.Add(cliente);
        Db.SaveChanges();
        return cliente;
    }

    /// <summary>Agrega un fiado "viejo" (hace N días) sin pasar por el servicio.</summary>
    public void AgregarFiadoAntiguo(int idCliente, decimal total, int haceDias)
    {
        Db.Ventas.Add(new Venta
        {
            IdCliente = idCliente, IdUsuario = IdEmpleado, Tipo = Venta.TipoFiado,
            Total = total, Fecha = DateTime.UtcNow.AddDays(-haceDias)
        });
        Db.SaveChanges();
    }

    /// <summary>Agrega un abono "viejo" (hace N días) sin pasar por el servicio.</summary>
    public void AgregarAbonoAntiguo(int idCliente, decimal monto, int haceDias)
    {
        Db.Abonos.Add(new Abono
        {
            IdCliente = idCliente, IdUsuario = IdEmpleado, Monto = monto,
            Fecha = DateTime.UtcNow.AddDays(-haceDias)
        });
        Db.SaveChanges();
    }
}
