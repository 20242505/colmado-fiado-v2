using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace Fiado.Api.Modelos;

// =====================================================================
// Entidades de Entity Framework Core.
// Cada clase representa una tabla de db/schema.sql y cada propiedad una
// columna. Los atributos [Table] y [Column] dicen el nombre EXACTO en la
// base de datos, porque el esquema SQL es la fuente de verdad: EF Core
// no crea ni modifica tablas (no usamos migraciones).
//
// Solo se mapean las tablas que usa el mÃ³dulo de fiado. Las demÃ¡s
// (proveedores, compras, gastos, cierres...) las mapea su propio servicio.
// =====================================================================

/// <summary>Tabla configuracion: parÃ¡metros clave/valor que el dueÃ±o puede cambiar.</summary>
[Table("configuracion")]
public class Configuracion
{
    [Key, Column("clave")] public string Clave { get; set; } = "";
    [Column("valor")] public string Valor { get; set; } = "";
    [Column("descripcion")] public string? Descripcion { get; set; }
    [Column("fecha_actualizacion")] public DateTime FechaActualizacion { get; set; } = DateTime.UtcNow;
}

/// <summary>Tabla roles: 'dueno' o 'empleado'.</summary>
[Table("roles")]
public class Rol
{
    // Nombres de rol tal como estÃ¡n guardados en la base.
    public const string Dueno = "dueno";
    public const string Empleado = "empleado";

    [Key, Column("id_rol")] public int IdRol { get; set; }
    [Column("nombre")] public string Nombre { get; set; } = "";
    [Column("descripcion")] public string? Descripcion { get; set; }
}

/// <summary>Tabla usuarios: quienes usan el sistema (dueÃ±o y empleados).</summary>
[Table("usuarios")]
public class Usuario
{
    [Key, Column("id_usuario")] public int IdUsuario { get; set; }
    [Column("nombre")] public string Nombre { get; set; } = "";
    [Column("nombre_usuario")] public string NombreUsuario { get; set; } = "";
    [Column("clave_hash")] public string ClaveHash { get; set; } = "";
    [Column("id_rol")] public int IdRol { get; set; }
    [Column("activo")] public bool Activo { get; set; } = true;
    [Column("fecha_creacion")] public DateTime FechaCreacion { get; set; } = DateTime.UtcNow;

    // NavegaciÃ³n: el rol del usuario (FK id_rol).
    [ForeignKey(nameof(IdRol))] public Rol? Rol { get; set; }
}

/// <summary>Tabla clientes. El saldo NO es columna: se calcula (regla R1).</summary>
[Table("clientes")]
public class Cliente
{
    [Key, Column("id_cliente")] public int IdCliente { get; set; }
    [Column("nombre")] public string Nombre { get; set; } = "";
    [Column("cedula")] public string? Cedula { get; set; }
    [Column("telefono")] public string? Telefono { get; set; }
    [Column("direccion")] public string? Direccion { get; set; }
    [Column("limite_credito", TypeName = "decimal(12,2)")] public decimal LimiteCredito { get; set; }
    [Column("activo")] public bool Activo { get; set; } = true;
    [Column("fecha_registro")] public DateTime FechaRegistro { get; set; } = DateTime.UtcNow;

    public List<Venta> Ventas { get; set; } = new();
    public List<Abono> Abonos { get; set; } = new();
}

/// <summary>Tabla productos. El fiado la usa para tomar precios y descontar existencia.</summary>
[Table("productos")]
public class Producto
{
    [Key, Column("id_producto")] public int IdProducto { get; set; }
    [Column("codigo")] public string Codigo { get; set; } = "";
    [Column("nombre")] public string Nombre { get; set; } = "";
    [Column("id_categoria")] public int IdCategoria { get; set; }
    [Column("precio_compra", TypeName = "decimal(12,2)")] public decimal PrecioCompra { get; set; }
    [Column("precio_venta", TypeName = "decimal(12,2)")] public decimal PrecioVenta { get; set; }
    [Column("existencia")] public int Existencia { get; set; }
    [Column("existencia_minima")] public int ExistenciaMinima { get; set; }
    [Column("activo")] public bool Activo { get; set; } = true;
}

/// <summary>Tabla ventas: de contado o a fiado (columna tipo).</summary>
[Table("ventas")]
public class Venta
{
    public const string TipoContado = "contado";
    public const string TipoFiado = "fiado";

    [Key, Column("id_venta")] public int IdVenta { get; set; }
    [Column("fecha")] public DateTime Fecha { get; set; } = DateTime.UtcNow;
    [Column("tipo")] public string Tipo { get; set; } = TipoFiado;
    [Column("id_cliente")] public int? IdCliente { get; set; }
    [Column("id_usuario")] public int IdUsuario { get; set; }
    [Column("total", TypeName = "decimal(12,2)")] public decimal Total { get; set; }
    [Column("excede_limite")] public bool ExcedeLimite { get; set; }
    [Column("autorizada_por")] public int? AutorizadaPor { get; set; }
    [Column("nota")] public string? Nota { get; set; }

    [ForeignKey(nameof(IdCliente))] public Cliente? Cliente { get; set; }
    public List<DetalleVenta> Detalles { get; set; } = new();
}

/// <summary>Tabla detalle_venta: cada producto de una venta.</summary>
[Table("detalle_venta")]
public class DetalleVenta
{
    [Key, Column("id_detalle_venta")] public int IdDetalleVenta { get; set; }
    [Column("id_venta")] public int IdVenta { get; set; }
    [Column("id_producto")] public int IdProducto { get; set; }
    [Column("cantidad")] public int Cantidad { get; set; }
    [Column("precio_unitario", TypeName = "decimal(12,2)")] public decimal PrecioUnitario { get; set; }
    [Column("subtotal", TypeName = "decimal(12,2)")] public decimal Subtotal { get; set; }

    [ForeignKey(nameof(IdVenta))] public Venta? Venta { get; set; }
    [ForeignKey(nameof(IdProducto))] public Producto? Producto { get; set; }
}

/// <summary>Tabla abonos: pagos del cliente a su cuenta (saldo general).</summary>
[Table("abonos")]
public class Abono
{
    [Key, Column("id_abono")] public int IdAbono { get; set; }
    [Column("id_cliente")] public int IdCliente { get; set; }
    [Column("id_usuario")] public int IdUsuario { get; set; }
    [Column("fecha")] public DateTime Fecha { get; set; } = DateTime.UtcNow;
    [Column("monto", TypeName = "decimal(12,2)")] public decimal Monto { get; set; }
    [Column("nota")] public string? Nota { get; set; }

    [ForeignKey(nameof(IdCliente))] public Cliente? Cliente { get; set; }
}
