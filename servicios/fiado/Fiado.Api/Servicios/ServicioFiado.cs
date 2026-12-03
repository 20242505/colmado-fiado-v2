using Fiado.Api.Datos;
using Fiado.Api.Dtos;
using Fiado.Api.Modelos;
using Microsoft.EntityFrameworkCore;

namespace Fiado.Api.Servicios;

/// <summary>
/// Lógica del fiado: saldo, fiar una venta, abonos, estado de cuenta y atrasos.
/// Las reglas R1..R8 y decisiones D1..D15 están en docs/reglas_fiado.md.
/// </summary>
public class ServicioFiado
{
    private readonly ColmadoContext _db;
    private readonly ServicioConfiguracion _configuracion;
    private readonly ServicioPermisos _permisos;

    public ServicioFiado(ColmadoContext db, ServicioConfiguracion configuracion, ServicioPermisos permisos)
    {
        _db = db;
        _configuracion = configuracion;
        _permisos = permisos;
    }

    // =================================================================
    // SALDO (R1): suma de ventas fiadas - suma de abonos
    // =================================================================

    /// <summary>Saldo actual de un cliente.</summary>
    public async Task<decimal> CalcularSaldoAsync(int idCliente)
    {
        var totalFiado = await _db.Ventas
            .Where(v => v.IdCliente == idCliente && v.Tipo == Venta.TipoFiado)
            .SumAsync(v => v.Total);

        var totalAbonado = await _db.Abonos
            .Where(a => a.IdCliente == idCliente)
            .SumAsync(a => a.Monto);

        return totalFiado - totalAbonado;
    }

    /// <summary>Saldo de todos los clientes en solo dos consultas (para listados).</summary>
    public async Task<Dictionary<int, decimal>> CalcularSaldosAsync()
    {
        var fiados = await _db.Ventas
            .Where(v => v.Tipo == Venta.TipoFiado && v.IdCliente != null)
            .GroupBy(v => v.IdCliente!.Value)
            .Select(g => new { IdCliente = g.Key, Total = g.Sum(v => v.Total) })
            .ToListAsync();

        var abonos = await _db.Abonos
            .GroupBy(a => a.IdCliente)
            .Select(g => new { IdCliente = g.Key, Total = g.Sum(a => a.Monto) })
            .ToListAsync();

        var saldos = fiados.ToDictionary(f => f.IdCliente, f => f.Total);
        foreach (var a in abonos)
            saldos[a.IdCliente] = saldos.GetValueOrDefault(a.IdCliente) - a.Total;
        return saldos;
    }

    /// <summary>Convierte un cliente y su saldo en el DTO que devuelve la API.</summary>
    public static ClienteDto CrearClienteDto(Cliente c, decimal saldo) => new()
    {
        IdCliente = c.IdCliente,
        Nombre = c.Nombre,
        Cedula = c.Cedula,
        Telefono = c.Telefono,
        Direccion = c.Direccion,
        Activo = c.Activo,
        FechaRegistro = c.FechaRegistro,
        LimiteCredito = c.LimiteCredito,
        Saldo = saldo,
        Disponible = Math.Max(0, c.LimiteCredito - saldo)
    };

    // =================================================================
    // CONCURRENCIA: dos cajas trabajando al mismo tiempo
    // =================================================================

    /// <summary>
    /// Ejecuta la operación en una transacción: si algo falla, no se guarda nada.
    /// Con BloquearClienteAsync evita que dos ventas o abonos del mismo cliente
    /// calculen el saldo a la vez (límite saltado o saldo negativo).
    /// </summary>
    private async Task<T> EnTransaccionAsync<T>(Func<Task<T>> operacion)
    {
        if (!_db.Database.IsRelational()) return await operacion();   // pruebas con base en memoria

        // Con EnableRetryOnFailure la transacción debe ir dentro de la estrategia de reintentos.
        return await _db.Database.CreateExecutionStrategy().ExecuteAsync(async () =>
        {
            _db.ChangeTracker.Clear();
            await using var transaccion = await _db.Database.BeginTransactionAsync();
            var resultado = await operacion();
            await transaccion.CommitAsync();
            return resultado;
        });
    }

    /// <summary>Lee el cliente y lo deja bloqueado (UPDLOCK) hasta el final de la transacción.</summary>
    private async Task<Cliente?> BloquearClienteAsync(int idCliente) =>
        _db.Database.IsRelational()
            ? await _db.Clientes
                .FromSqlInterpolated($"SELECT * FROM clientes WITH (UPDLOCK, ROWLOCK) WHERE id_cliente = {idCliente}")
                .FirstOrDefaultAsync()
            : await _db.Clientes.FindAsync(idCliente);

    /// <summary>
    /// Descuenta existencia con un solo UPDATE que revisa y resta a la vez
    /// (existencia = existencia - n WHERE existencia >= n). Así dos ventas
    /// simultáneas no pisan el valor de la otra ni dejan existencia negativa.
    /// </summary>
    private async Task DescontarExistenciaAsync(Producto producto, int cantidad)
    {
        if (!_db.Database.IsRelational())
        {
            producto.Existencia -= cantidad;
            return;
        }

        var filas = await _db.Productos
            .Where(p => p.IdProducto == producto.IdProducto && p.Existencia >= cantidad)
            .ExecuteUpdateAsync(s => s.SetProperty(p => p.Existencia, p => p.Existencia - cantidad));
        if (filas == 0)
            throw new ReglaNegocioException(CodigosError.SinExistencia,
                $"Ya no hay suficiente {producto.Nombre}: otra venta se llevó la existencia.", 409);
    }

    // =================================================================
    // FIAR UNA VENTA (CU-F02) — incluye "Verificar límite de crédito"
    // =================================================================

    public Task<ResultadoFiadoDto> FiarVentaAsync(FiarVentaDto datos) =>
        EnTransaccionAsync(() => FiarVentaEnTransaccionAsync(datos));

    private async Task<ResultadoFiadoDto> FiarVentaEnTransaccionAsync(FiarVentaDto datos)
    {
        // 1. ¿Quién vende? Debe ser un usuario activo (empleado o dueño).
        var vendedor = await _permisos.ObtenerUsuarioActivoAsync(datos.IdUsuario!.Value);

        // 2. El cliente debe existir y estar activo (D9). Queda bloqueado hasta terminar,
        //    para que otra venta o abono del mismo cliente no calcule el saldo a la vez.
        var cliente = await BloquearClienteAsync(datos.IdCliente!.Value)
            ?? throw ReglaNegocioException.NoEncontrado($"No existe el cliente {datos.IdCliente}.");
        if (!cliente.Activo)
            throw new ReglaNegocioException(CodigosError.ClienteInactivo,
                $"El cliente {cliente.Nombre} está inactivo y no puede recibir fiado.", 409);

        if (datos.Productos.Count == 0)
            throw ReglaNegocioException.DatosInvalidos("La venta debe tener al menos un producto.");
        if (datos.Productos.Any(p => p?.IdProducto is null))
            throw ReglaNegocioException.DatosInvalidos("Cada producto de la venta debe traer idProducto y cantidad.");

        // 3. Si el mismo producto viene dos veces, se suman las cantidades.
        var pedido = datos.Productos
            .GroupBy(p => p.IdProducto!.Value)
            .Select(g => new { IdProducto = g.Key, Cantidad = g.Sum(p => p.Cantidad) })
            .ToList();

        // 4. Buscar los productos y verificar existencia (flujo alternativo "sin existencia").
        var ids = pedido.Select(p => p.IdProducto).ToList();
        var productos = await _db.Productos.Where(p => ids.Contains(p.IdProducto))
                                           .ToDictionaryAsync(p => p.IdProducto);

        var lineas = new List<DetalleVenta>();
        foreach (var item in pedido)
        {
            if (!productos.TryGetValue(item.IdProducto, out var producto) || !producto.Activo)
                throw ReglaNegocioException.NoEncontrado($"No existe o no está activo el producto {item.IdProducto}.");

            if (producto.Existencia < item.Cantidad)
                throw new ReglaNegocioException(CodigosError.SinExistencia,
                    $"No hay suficiente {producto.Nombre}: hay {producto.Existencia} y se piden {item.Cantidad}.", 409);

            // El precio sale de la base, no del front (D10).
            lineas.Add(new DetalleVenta
            {
                IdProducto = producto.IdProducto,
                Producto = producto,
                Cantidad = item.Cantidad,
                PrecioUnitario = producto.PrecioVenta,
                Subtotal = producto.PrecioVenta * item.Cantidad
            });
        }

        var total = lineas.Sum(l => l.Subtotal);

        // 5. VERIFICAR LÍMITE DE CRÉDITO (R3): saldo actual + venta <= límite.
        var saldoAnterior = await CalcularSaldoAsync(cliente.IdCliente);
        var saldoNuevo = saldoAnterior + total;
        var excedeLimite = saldoNuevo > cliente.LimiteCredito;   // D2: llegar exacto al límite sí se permite
        int? autorizadaPor = null;

        if (excedeLimite)
        {
            // 5a. Sin autorización: se rechaza con un mensaje claro (extend "Rechazar por límite excedido").
            if (datos.IdUsuarioAutoriza is null)
                throw new ReglaNegocioException(CodigosError.LimiteExcedido,
                    $"Límite de crédito excedido: {cliente.Nombre} debe {Formato.Dinero(saldoAnterior)} " +
                    $"y su límite es {Formato.Dinero(cliente.LimiteCredito)}. " +
                    $"Con esta venta de {Formato.Dinero(total)} quedaría en {Formato.Dinero(saldoNuevo)} " +
                    $"({Formato.Dinero(saldoNuevo - cliente.LimiteCredito)} por encima). " +
                    "Solo el dueño puede autorizar la excepción.", 409);

            // 5b. Con autorización: el autorizador debe ser un DUEÑO activo (R4).
            //     Si no existe, está inactivo o no es dueño: AUTORIZACION_INVALIDA (docs/reglas_fiado.md).
            var autorizador = await _db.Usuarios.Include(u => u.Rol)
                                                .FirstOrDefaultAsync(u => u.IdUsuario == datos.IdUsuarioAutoriza.Value);
            if (autorizador is null || !autorizador.Activo || !ServicioPermisos.EsDueno(autorizador))
                throw new ReglaNegocioException(CodigosError.AutorizacionInvalida,
                    "Solo un dueño activo puede autorizar fiar por encima del límite.", 403);

            autorizadaPor = autorizador.IdUsuario;   // se guarda QUIÉN autorizó
        }

        // 6. Registrar la venta y descontar el inventario (D11).
        //    SaveChanges guarda todo junto: si algo falla, no se guarda nada.
        var venta = new Venta
        {
            Fecha = DateTime.UtcNow,
            Tipo = Venta.TipoFiado,
            IdCliente = cliente.IdCliente,
            IdUsuario = vendedor.IdUsuario,
            Total = total,
            ExcedeLimite = excedeLimite,
            AutorizadaPor = autorizadaPor,
            Nota = datos.Nota,
            Detalles = lineas
        };
        _db.Ventas.Add(venta);
        foreach (var linea in lineas)
            await DescontarExistenciaAsync(linea.Producto!, linea.Cantidad);

        await _db.SaveChangesAsync();

        // 7. Aviso si el cliente tiene atraso (D8: se permite fiar, pero se avisa).
        string? aviso = null;
        var atraso = EvaluarAtraso(await CargarMovimientosDeClienteAsync(cliente.IdCliente),
                                   DateTime.UtcNow, await _configuracion.ObtenerDiasParaAtrasoAsync());
        if (atraso.EnAtraso)
            aviso = $"Atención: {cliente.Nombre} tiene {atraso.Dias} días sin abonar. Recuérdele pasar a pagar.";
        if (excedeLimite)
            aviso = (aviso is null ? "" : aviso + " ") + "Venta registrada por encima del límite con autorización del dueño.";

        return new ResultadoFiadoDto
        {
            IdVenta = venta.IdVenta,
            IdCliente = cliente.IdCliente,
            Cliente = cliente.Nombre,
            Fecha = venta.Fecha,
            Total = total,
            SaldoAnterior = saldoAnterior,
            SaldoNuevo = saldoNuevo,
            LimiteCredito = cliente.LimiteCredito,
            Disponible = Math.Max(0, cliente.LimiteCredito - saldoNuevo),
            ExcedeLimite = excedeLimite,
            AutorizadaPor = autorizadaPor,
            Aviso = aviso,
            Productos = lineas.Select(l => new LineaVentaResultadoDto
            {
                IdProducto = l.IdProducto,
                Producto = l.Producto!.Nombre,
                Cantidad = l.Cantidad,
                PrecioUnitario = l.PrecioUnitario,
                Subtotal = l.Subtotal
            }).ToList()
        };
    }

    // =================================================================
    // REGISTRAR ABONO (CU-F03) — parcial o total, al saldo general (R5)
    // =================================================================

    public Task<ResultadoAbonoDto> RegistrarAbonoAsync(RegistrarAbonoDto datos) =>
        EnTransaccionAsync(() => RegistrarAbonoEnTransaccionAsync(datos));

    private async Task<ResultadoAbonoDto> RegistrarAbonoEnTransaccionAsync(RegistrarAbonoDto datos)
    {
        var usuario = await _permisos.ObtenerUsuarioActivoAsync(datos.IdUsuario!.Value);

        // Bloqueado hasta terminar: dos abonos simultáneos no pueden dejar el saldo negativo.
        var cliente = await BloquearClienteAsync(datos.IdCliente!.Value)
            ?? throw ReglaNegocioException.NoEncontrado($"No existe el cliente {datos.IdCliente}.");

        var monto = datos.Monto!.Value;
        if (monto <= 0)
            throw new ReglaNegocioException(CodigosError.AbonoInvalido, "El monto del abono debe ser mayor que cero.");
        // La base guarda 2 decimales: 1.999 se guardaría como 2.00 y el saldo informado no cuadraría.
        if (decimal.Round(monto, 2) != monto)
            throw new ReglaNegocioException(CodigosError.AbonoInvalido, "El monto del abono no puede tener más de 2 decimales.");

        var saldoAnterior = await CalcularSaldoAsync(cliente.IdCliente);
        if (saldoAnterior <= 0)
            throw new ReglaNegocioException(CodigosError.AbonoInvalido,
                $"{cliente.Nombre} no tiene saldo pendiente.");

        // D5: no se permite abonar más de lo que se debe (no hay saldo a favor).
        if (monto > saldoAnterior)
            throw new ReglaNegocioException(CodigosError.AbonoInvalido,
                $"El abono ({Formato.Dinero(monto)}) es mayor que el saldo ({Formato.Dinero(saldoAnterior)}).");

        var abono = new Abono
        {
            IdCliente = cliente.IdCliente,
            IdUsuario = usuario.IdUsuario,
            Fecha = DateTime.UtcNow,
            Monto = monto,
            Nota = datos.Nota
        };
        _db.Abonos.Add(abono);
        await _db.SaveChangesAsync();

        var saldoNuevo = saldoAnterior - monto;
        return new ResultadoAbonoDto
        {
            IdAbono = abono.IdAbono,
            IdCliente = cliente.IdCliente,
            Cliente = cliente.Nombre,
            Fecha = abono.Fecha,
            SaldoAnterior = saldoAnterior,
            Monto = monto,
            SaldoNuevo = saldoNuevo,
            CuentaSaldada = saldoNuevo == 0
        };
    }

    // =================================================================
    // ESTADO DE CUENTA (CU-F04) — saldo, límite, atraso e historial
    // =================================================================

    public async Task<EstadoCuentaDto> ObtenerEstadoCuentaAsync(int idCliente)
    {
        var cliente = await _db.Clientes.FindAsync(idCliente)
            ?? throw ReglaNegocioException.NoEncontrado($"No existe el cliente {idCliente}.");

        // Ventas fiadas con sus productos (para describir cada movimiento).
        var ventas = await _db.Ventas
            .Where(v => v.IdCliente == idCliente && v.Tipo == Venta.TipoFiado)
            .Include(v => v.Detalles).ThenInclude(d => d.Producto)
            .ToListAsync();
        var abonos = await _db.Abonos.Where(a => a.IdCliente == idCliente).ToListAsync();

        // Unir fiados y abonos en una sola lista ordenada por fecha.
        var movimientos = ventas.Select(v => new MovimientoDto
            {
                Fecha = v.Fecha,
                Tipo = Venta.TipoFiado,
                IdReferencia = v.IdVenta,
                Monto = v.Total,
                Descripcion = string.Join(", ", v.Detalles.Select(d => $"{d.Cantidad} x {d.Producto?.Nombre}"))
                              + (v.ExcedeLimite ? " (excepción autorizada por el dueño)" : "")
            })
            .Concat(abonos.Select(a => new MovimientoDto
            {
                Fecha = a.Fecha,
                Tipo = "abono",
                IdReferencia = a.IdAbono,
                Monto = a.Monto,
                Descripcion = string.IsNullOrWhiteSpace(a.Nota) ? "Abono" : $"Abono: {a.Nota}"
            }))
            .OrderBy(m => m.Fecha)
            .ThenBy(m => m.Tipo == "abono" ? 1 : 0)   // si coinciden en fecha, primero el fiado
            .ToList();

        // Saldo acumulado después de cada movimiento.
        decimal saldo = 0;
        foreach (var m in movimientos)
        {
            saldo += m.Tipo == Venta.TipoFiado ? m.Monto : -m.Monto;
            m.SaldoDespues = saldo;
        }

        var diasParaAtraso = await _configuracion.ObtenerDiasParaAtrasoAsync();
        var atraso = EvaluarAtraso(
            movimientos.Select(m => new Movimiento(m.Fecha, m.Tipo == Venta.TipoFiado, m.Monto)).ToList(),
            DateTime.UtcNow, diasParaAtraso);

        return new EstadoCuentaDto
        {
            Cliente = CrearClienteDto(cliente, saldo),
            TotalFiado = ventas.Sum(v => v.Total),
            TotalAbonado = abonos.Sum(a => a.Monto),
            ExcedeLimite = saldo > cliente.LimiteCredito,
            EnAtraso = atraso.EnAtraso,
            DiasSinPagar = atraso.FechaReferencia is null ? null : atraso.Dias,
            FechaReferencia = atraso.FechaReferencia,
            DiasParaAtraso = diasParaAtraso,
            Movimientos = movimientos
        };
    }

    // =================================================================
    // CLIENTES CON ATRASO (CU-F06) y SALDO EN LA CALLE
    // =================================================================

    public async Task<ReporteAtrasosDto> ListarAtrasadosAsync()
    {
        var diasParaAtraso = await _configuracion.ObtenerDiasParaAtrasoAsync();
        var ahora = DateTime.UtcNow;
        var clientes = await _db.Clientes.ToDictionaryAsync(c => c.IdCliente);
        var movimientosPorCliente = await CargarMovimientosAsync(null);

        var atrasados = new List<ClienteAtrasadoDto>();
        decimal totalEnLaCalle = 0;

        foreach (var (idCliente, movimientos) in movimientosPorCliente)
        {
            var resultado = EvaluarAtraso(movimientos, ahora, diasParaAtraso);
            totalEnLaCalle += resultado.Saldo;
            if (!resultado.EnAtraso) continue;

            var cliente = clientes[idCliente];
            atrasados.Add(new ClienteAtrasadoDto
            {
                IdCliente = idCliente,
                Nombre = cliente.Nombre,
                Telefono = cliente.Telefono,
                Saldo = resultado.Saldo,
                FechaReferencia = resultado.FechaReferencia!.Value,
                DiasSinPagar = resultado.Dias,
                MensajeRecordatorio =
                    $"Saludos, {cliente.Nombre}. Le recordamos que tiene un balance pendiente de " +
                    $"{Formato.Dinero(resultado.Saldo)} en el colmado. Han pasado {resultado.Dias} días " +
                    "sin abonar a su cuenta. Puede pasar a pagar cuando guste. ¡Gracias por preferirnos!"
            });
        }

        return new ReporteAtrasosDto
        {
            DiasParaAtraso = diasParaAtraso,
            CantidadAtrasados = atrasados.Count,
            TotalEnAtraso = atrasados.Sum(a => a.Saldo),
            TotalEnLaCalle = totalEnLaCalle,
            Clientes = atrasados.OrderByDescending(a => a.DiasSinPagar).ToList()
        };
    }

    /// <summary>Total que deben todos los clientes juntos.</summary>
    public async Task<SaldoEnLaCalleDto> ObtenerSaldoEnLaCalleAsync()
    {
        var saldos = await CalcularSaldosAsync();
        return new SaldoEnLaCalleDto
        {
            TotalEnLaCalle = saldos.Values.Where(s => s > 0).Sum(),
            ClientesConSaldo = saldos.Values.Count(s => s > 0),
            FechaConsulta = DateTime.UtcNow
        };
    }

    // =================================================================
    // REGLA DE ATRASO (R6 + decisión D6)
    // =================================================================

    /// <summary>Un movimiento simplificado: fecha, si es fiado (suma) o abono (resta), y monto.</summary>
    public record Movimiento(DateTime Fecha, bool EsFiado, decimal Monto);

    /// <summary>Resultado de evaluar el atraso de un cliente.</summary>
    public record ResultadoAtraso(decimal Saldo, bool EnAtraso, int Dias, DateTime? FechaReferencia);

    /// <summary>
    /// Decide si un cliente está atrasado. Es una función "pura" (no usa la base),
    /// por eso se puede probar fácil.
    ///
    /// Se recorren los movimientos en orden llevando el saldo:
    ///  - primerFiadoPendiente = primer fiado hecho cuando el saldo estaba en 0.
    ///  - ultimoAbono = fecha del último abono.
    /// Fecha de referencia = la más reciente de las dos.
    /// Atrasado = saldo > 0  Y  días desde la referencia > N.
    /// </summary>
    public static ResultadoAtraso EvaluarAtraso(IEnumerable<Movimiento> movimientos, DateTime ahora, int diasParaAtraso)
    {
        decimal saldo = 0;
        DateTime? primerFiadoPendiente = null;
        DateTime? ultimoAbono = null;

        foreach (var m in movimientos.OrderBy(m => m.Fecha).ThenBy(m => m.EsFiado ? 0 : 1))
        {
            if (m.EsFiado)
            {
                if (saldo <= 0) primerFiadoPendiente = m.Fecha;   // empieza una deuda nueva
                saldo += m.Monto;
            }
            else
            {
                saldo -= m.Monto;
                ultimoAbono = m.Fecha;
                if (saldo <= 0) primerFiadoPendiente = null;      // quedó saldado
            }
        }

        if (saldo <= 0)
            return new ResultadoAtraso(0, false, 0, null);

        // La más reciente entre el último abono y el primer fiado pendiente.
        var referencia = ultimoAbono is null || primerFiadoPendiente > ultimoAbono
            ? primerFiadoPendiente!.Value
            : ultimoAbono.Value;

        var dias = (int)Math.Floor((ahora - referencia).TotalDays);   // días completos
        return new ResultadoAtraso(saldo, dias > diasParaAtraso, dias, referencia);   // D7: "más de N"
    }

    /// <summary>Carga fiados y abonos agrupados por cliente (de uno o de todos).</summary>
    private async Task<Dictionary<int, List<Movimiento>>> CargarMovimientosAsync(int? idCliente)
    {
        var ventas = await _db.Ventas
            .Where(v => v.Tipo == Venta.TipoFiado && v.IdCliente != null
                        && (idCliente == null || v.IdCliente == idCliente))
            .Select(v => new { IdCliente = v.IdCliente!.Value, v.Fecha, v.Total })
            .ToListAsync();

        var abonos = await _db.Abonos
            .Where(a => idCliente == null || a.IdCliente == idCliente)
            .Select(a => new { a.IdCliente, a.Fecha, a.Monto })
            .ToListAsync();

        var resultado = new Dictionary<int, List<Movimiento>>();
        foreach (var v in ventas)
            ObtenerLista(resultado, v.IdCliente).Add(new Movimiento(v.Fecha, true, v.Total));
        foreach (var a in abonos)
            ObtenerLista(resultado, a.IdCliente).Add(new Movimiento(a.Fecha, false, a.Monto));
        return resultado;
    }

    // Movimientos de un solo cliente (se usa al fiar para dar el aviso de atraso).
    private async Task<List<Movimiento>> CargarMovimientosDeClienteAsync(int idCliente) =>
        (await CargarMovimientosAsync(idCliente)).GetValueOrDefault(idCliente) ?? new List<Movimiento>();

    private static List<Movimiento> ObtenerLista(Dictionary<int, List<Movimiento>> d, int id)
    {
        if (!d.TryGetValue(id, out var lista)) d[id] = lista = new List<Movimiento>();
        return lista;
    }
}
