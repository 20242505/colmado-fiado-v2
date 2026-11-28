using Fiado.Api.Modelos;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

namespace Fiado.Api.Datos;

/// <summary>
/// Contexto de Entity Framework Core: la "puerta" a la base de datos.
/// Cada DbSet es una tabla. Los nombres de tablas y columnas vienen de los
/// atributos [Table] y [Column] de las entidades (ver Modelos/Entidades.cs).
/// </summary>
public class ColmadoContext : DbContext
{
    public ColmadoContext(DbContextOptions<ColmadoContext> opciones) : base(opciones) { }

    public DbSet<Configuracion> Configuracion => Set<Configuracion>();
    public DbSet<Rol> Roles => Set<Rol>();
    public DbSet<Usuario> Usuarios => Set<Usuario>();
    public DbSet<Cliente> Clientes => Set<Cliente>();
    public DbSet<Producto> Productos => Set<Producto>();
    public DbSet<Venta> Ventas => Set<Venta>();
    public DbSet<DetalleVenta> DetallesVenta => Set<DetalleVenta>();
    public DbSet<Abono> Abonos => Set<Abono>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        // Relaciones uno-a-muchos que EF no puede adivinar solo con atributos.
        modelBuilder.Entity<Venta>()
            .HasOne(v => v.Cliente).WithMany(c => c.Ventas).HasForeignKey(v => v.IdCliente);

        modelBuilder.Entity<Abono>()
            .HasOne(a => a.Cliente).WithMany(c => c.Abonos).HasForeignKey(a => a.IdCliente);

        modelBuilder.Entity<DetalleVenta>()
            .HasOne(d => d.Venta).WithMany(v => v.Detalles).HasForeignKey(d => d.IdVenta);

        // Las fechas se guardan en UTC (columnas DATETIME2), pero SQL Server no
        // guarda "de qué zona" son. Al leerlas se marcan como UTC para que el JSON
        // salga con "Z" (2026-11-27T14:30:00Z) y el front las convierta a hora local.
        var comoUtc = new ValueConverter<DateTime, DateTime>(
            alGuardar => alGuardar,
            alLeer => DateTime.SpecifyKind(alLeer, DateTimeKind.Utc));

        foreach (var entidad in modelBuilder.Model.GetEntityTypes())
            foreach (var propiedad in entidad.GetProperties().Where(p => p.ClrType == typeof(DateTime)))
                propiedad.SetValueConverter(comoUtc);
    }
}
