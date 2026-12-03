using Fiado.Api.Dtos;
using Fiado.Api.Servicios;
using static Fiado.Pruebas.EscenarioPrueba;

namespace Fiado.Pruebas;

/// <summary>
/// Pruebas de la lógica de fiado. Cada prueba sigue el patrón
/// Preparar (Arrange) - Actuar (Act) - Verificar (Assert).
/// </summary>
public class PruebasFiado
{
    // Ayudante: arma la petición de fiar una venta.
    private static FiarVentaDto Venta(int idCliente, int idProducto, int cantidad,
                                      int idUsuario = IdEmpleado, int? autoriza = null) => new()
    {
        IdUsuario = idUsuario,
        IdCliente = idCliente,
        IdUsuarioAutoriza = autoriza,
        Productos = new() { new LineaVentaDto { IdProducto = idProducto, Cantidad = cantidad } }
    };

    // ------------------------------------------------------------------
    // 1. Fiar dentro del límite
    // ------------------------------------------------------------------
    [Fact]
    public async Task FiarDentroDelLimite_RegistraVenta_AumentaSaldo_YDescuentaInventario()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("María", limite: 1000m);

        // 2 aceites x 250 = 500 (saldo 0 + 500 <= 1000)
        var r = await e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 2));

        Assert.Equal(500m, r.Total);
        Assert.Equal(0m, r.SaldoAnterior);
        Assert.Equal(500m, r.SaldoNuevo);
        Assert.Equal(500m, r.Disponible);
        Assert.False(r.ExcedeLimite);
        Assert.Equal(500m, await e.Fiado.CalcularSaldoAsync(cliente.IdCliente));
        Assert.Equal(8, e.Db.Productos.Find(IdAceite)!.Existencia);   // 10 - 2
    }

    [Fact]
    public async Task FiarJustoHastaElLimite_SePermite()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Luis", limite: 500m);

        var r = await e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 2));   // exactamente 500

        Assert.Equal(500m, r.SaldoNuevo);
        Assert.Equal(0m, r.Disponible);
    }

    // ------------------------------------------------------------------
    // 2. Fiar pasando el límite
    // ------------------------------------------------------------------
    [Fact]
    public async Task FiarPasandoElLimite_SinAutorizacion_SeRechaza_YNoGuardaNada()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ramón", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 900m, haceDias: 2);

        // 900 + 250 = 1150 > 1000
        var error = await Assert.ThrowsAsync<ReglaNegocioException>(
            () => e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 1)));

        Assert.Equal(CodigosError.LimiteExcedido, error.Codigo);
        Assert.Equal(409, error.EstadoHttp);
        Assert.Contains("RD$1,150.00", error.Message);                       // mensaje claro
        Assert.Equal(900m, await e.Fiado.CalcularSaldoAsync(cliente.IdCliente));   // saldo igual
        Assert.Equal(10, e.Db.Productos.Find(IdAceite)!.Existencia);             // inventario igual
    }

    [Fact]
    public async Task FiarPasandoElLimite_ConAutorizacionDelDueno_SeRegistra_YGuardaQuienAutorizo()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ramón", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 900m, haceDias: 2);

        var r = await e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 1, autoriza: IdDueno));

        Assert.True(r.ExcedeLimite);
        Assert.Equal(IdDueno, r.AutorizadaPor);
        Assert.Equal(1150m, r.SaldoNuevo);
        var venta = e.Db.Ventas.Find(r.IdVenta)!;
        Assert.True(venta.ExcedeLimite);
        Assert.Equal(IdDueno, venta.AutorizadaPor);
    }

    [Fact]
    public async Task FiarPasandoElLimite_AutorizadoPorEmpleado_SeRechaza()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ramón", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 900m, haceDias: 2);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(
            () => e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 1, autoriza: IdEmpleado)));

        Assert.Equal(CodigosError.AutorizacionInvalida, error.Codigo);
        Assert.Equal(900m, await e.Fiado.CalcularSaldoAsync(cliente.IdCliente));
    }

    [Fact]
    public async Task FiarProductoSinExistencia_SeRechaza()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ana", limite: 10000m);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(
            () => e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 11)));   // hay 10

        Assert.Equal(CodigosError.SinExistencia, error.Codigo);
    }

    // ------------------------------------------------------------------
    // 3. Abono parcial
    // ------------------------------------------------------------------
    [Fact]
    public async Task AbonoParcial_ReduceElSaldo()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("José", limite: 2000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 620m, haceDias: 5);

        var r = await e.Fiado.RegistrarAbonoAsync(new RegistrarAbonoDto
            { IdUsuario = IdEmpleado, IdCliente = cliente.IdCliente, Monto = 200m });

        Assert.Equal(620m, r.SaldoAnterior);
        Assert.Equal(420m, r.SaldoNuevo);
        Assert.False(r.CuentaSaldada);
        Assert.Equal(420m, await e.Fiado.CalcularSaldoAsync(cliente.IdCliente));
    }

    // ------------------------------------------------------------------
    // 4. Abono que salda la deuda
    // ------------------------------------------------------------------
    [Fact]
    public async Task AbonoQueSaldaLaDeuda_DejaSaldoEnCero()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Carmen", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 225m, haceDias: 20);

        var r = await e.Fiado.RegistrarAbonoAsync(new RegistrarAbonoDto
            { IdUsuario = IdEmpleado, IdCliente = cliente.IdCliente, Monto = 225m });

        Assert.Equal(0m, r.SaldoNuevo);
        Assert.True(r.CuentaSaldada);
        var atrasos = await e.Fiado.ListarAtrasadosAsync();
        Assert.DoesNotContain(atrasos.Clientes, c => c.IdCliente == cliente.IdCliente);
    }

    [Fact]
    public async Task AbonoMayorQueElSaldo_SeRechaza()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Rosa", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 100m, haceDias: 1);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() =>
            e.Fiado.RegistrarAbonoAsync(new RegistrarAbonoDto
                { IdUsuario = IdEmpleado, IdCliente = cliente.IdCliente, Monto = 150m }));

        Assert.Equal(CodigosError.AbonoInvalido, error.Codigo);
    }

    // ------------------------------------------------------------------
    // 5. Cliente con atraso (N = 15 días)
    // ------------------------------------------------------------------
    [Fact]
    public async Task ClienteQueNoAbonaHaceMasDeNDias_ApareceComoAtrasado()
    {
        var e = new EscenarioPrueba();
        var atrasado = e.CrearCliente("José", limite: 2000m);
        e.AgregarFiadoAntiguo(atrasado.IdCliente, 1020m, haceDias: 40);
        e.AgregarAbonoAntiguo(atrasado.IdCliente, 400m, haceDias: 25);   // 25 > 15

        var alDia = e.CrearCliente("María", limite: 2000m);
        e.AgregarFiadoAntiguo(alDia.IdCliente, 500m, haceDias: 20);
        e.AgregarAbonoAntiguo(alDia.IdCliente, 100m, haceDias: 3);       // 3 <= 15

        var reporte = await e.Fiado.ListarAtrasadosAsync();

        var fila = Assert.Single(reporte.Clientes);
        Assert.Equal(atrasado.IdCliente, fila.IdCliente);
        Assert.Equal(620m, fila.Saldo);
        Assert.Equal(25, fila.DiasSinPagar);
        Assert.Contains("RD$620.00", fila.MensajeRecordatorio);
        Assert.Equal(1020m, reporte.TotalEnLaCalle);   // 620 + 400
    }

    [Fact]
    public async Task ClienteQueNuncaAbono_SeCuentaDesdeSuPrimerFiado()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ana", limite: 1500m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 270m, haceDias: 30);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 380m, haceDias: 5);

        var estado = await e.Fiado.ObtenerEstadoCuentaAsync(cliente.IdCliente);

        Assert.True(estado.EnAtraso);
        Assert.Equal(30, estado.DiasSinPagar);
        Assert.Equal(650m, estado.Cliente.Saldo);
        Assert.Equal(2, estado.Movimientos.Count);
        Assert.Equal(650m, estado.Movimientos[^1].SaldoDespues);
    }

    [Fact]
    public void ClienteQueSaldoTodoYVuelveAFiar_NoQuedaAtrasadoDeUnaVez()
    {
        var ahora = DateTime.UtcNow;
        var movimientos = new List<ServicioFiado.Movimiento>
        {
            new(ahora.AddDays(-120), EsFiado: true,  Monto: 300m),
            new(ahora.AddDays(-100), EsFiado: false, Monto: 300m),   // saldó
            new(ahora.AddDays(-1),   EsFiado: true,  Monto: 150m),   // fía de nuevo ayer
        };

        var r = ServicioFiado.EvaluarAtraso(movimientos, ahora, DiasParaAtraso);

        Assert.Equal(150m, r.Saldo);
        Assert.False(r.EnAtraso);
        Assert.Equal(1, r.Dias);
    }

    [Fact]
    public void JustoNDias_TodaviaNoEsAtraso_YNMasUnoSi()
    {
        var ahora = DateTime.UtcNow;
        var en15 = new[] { new ServicioFiado.Movimiento(ahora.AddDays(-15), true, 100m) };
        var en16 = new[] { new ServicioFiado.Movimiento(ahora.AddDays(-16), true, 100m) };

        Assert.False(ServicioFiado.EvaluarAtraso(en15, ahora, DiasParaAtraso).EnAtraso);
        Assert.True(ServicioFiado.EvaluarAtraso(en16, ahora, DiasParaAtraso).EnAtraso);
    }

    // ------------------------------------------------------------------
    // 6. Cliente nuevo
    // ------------------------------------------------------------------
    [Fact]
    public async Task ClienteNuevo_EmpiezaConLimiteInicialConfigurado_YSaldoCero()
    {
        var e = new EscenarioPrueba();

        var cliente = await e.Clientes.RegistrarAsync(new RegistrarClienteDto
            { IdUsuario = IdEmpleado, Nombre = "Félix Almonte", Telefono = "849-555-0108" });

        Assert.Equal(LimiteInicial, cliente.LimiteCredito);
        Assert.Equal(0m, cliente.Saldo);
        Assert.Equal(LimiteInicial, cliente.Disponible);
        Assert.True(cliente.Activo);

        var estado = await e.Fiado.ObtenerEstadoCuentaAsync(cliente.IdCliente);
        Assert.False(estado.EnAtraso);
        Assert.Empty(estado.Movimientos);
    }

    [Fact]
    public async Task ClienteNuevo_PuedeFiarHastaSuLimiteInicial()
    {
        var e = new EscenarioPrueba();
        var cliente = await e.Clientes.RegistrarAsync(new RegistrarClienteDto
            { IdUsuario = IdEmpleado, Nombre = "Félix Almonte" });

        await e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 4));   // 1000 = límite

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(
            () => e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdArroz, 1)));   // +40 lo pasa
        Assert.Equal(CodigosError.LimiteExcedido, error.Codigo);
    }

    // ------------------------------------------------------------------
    // Permisos: solo el dueño cambia límites (R7)
    // ------------------------------------------------------------------
    [Fact]
    public async Task EmpleadoNoPuedeCambiarLimite_DuenoSi()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Yesenia", limite: 1000m);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() =>
            e.Clientes.DefinirLimiteAsync(cliente.IdCliente,
                new DefinirLimiteDto { IdUsuario = IdEmpleado, NuevoLimite = 5000m }));
        Assert.Equal(CodigosError.PermisoDenegado, error.Codigo);

        var r = await e.Clientes.DefinirLimiteAsync(cliente.IdCliente,
            new DefinirLimiteDto { IdUsuario = IdDueno, NuevoLimite = 5000m });
        Assert.Equal(1000m, r.LimiteAnterior);
        Assert.Equal(5000m, r.LimiteNuevo);
    }

    // ------------------------------------------------------------------
    // Dinero y errores (revisión externa)
    // ------------------------------------------------------------------
    [Fact]
    public async Task AbonoConMasDeDosDecimales_SeRechaza_YNoGuardaNada()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Pura", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 20m, haceDias: 1);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() =>
            e.Fiado.RegistrarAbonoAsync(new RegistrarAbonoDto { IdUsuario = IdEmpleado, IdCliente = cliente.IdCliente, Monto = 1.999m }));

        Assert.Equal(CodigosError.AbonoInvalido, error.Codigo);
        Assert.Equal(20m, await e.Fiado.CalcularSaldoAsync(cliente.IdCliente));
    }

    [Fact]
    public async Task LimiteConMasDeDosDecimales_SeRechaza()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Tomás", limite: 1000m);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() =>
            e.Clientes.DefinirLimiteAsync(cliente.IdCliente,
                new DefinirLimiteDto { IdUsuario = IdDueno, NuevoLimite = 1500.005m }));

        Assert.Equal(CodigosError.DatosInvalidos, error.Codigo);
    }

    [Fact]
    public async Task VentaConProductoNulo_DaErrorDeDatos_NoUnErrorInterno()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Nelson", limite: 1000m);
        var datos = Venta(cliente.IdCliente, IdArroz, 1);
        datos.Productos.Add(null!);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() => e.Fiado.FiarVentaAsync(datos));

        Assert.Equal(CodigosError.DatosInvalidos, error.Codigo);
    }

    [Fact]
    public async Task AutorizadorQueNoExiste_DaAutorizacionInvalida()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Ramón", limite: 1000m);
        e.AgregarFiadoAntiguo(cliente.IdCliente, 900m, haceDias: 2);

        var error = await Assert.ThrowsAsync<ReglaNegocioException>(() =>
            e.Fiado.FiarVentaAsync(Venta(cliente.IdCliente, IdAceite, 1, autoriza: 999)));

        Assert.Equal(CodigosError.AutorizacionInvalida, error.Codigo);
        Assert.Equal(403, error.EstadoHttp);
    }

    [Fact]
    public async Task EditarSinEnviarActivo_NoReactivaAUnClienteDesactivado()
    {
        var e = new EscenarioPrueba();
        var cliente = e.CrearCliente("Altagracia", limite: 1000m);
        cliente.Activo = false;
        e.Db.SaveChanges();

        var r = await e.Clientes.EditarAsync(cliente.IdCliente,
            new EditarClienteDto { IdUsuario = IdEmpleado, Nombre = "Altagracia Peña" });

        Assert.False(r.Activo);
        Assert.Equal("Altagracia Peña", r.Nombre);
    }
}
