# Reglas de fiado portadas del servicio de Eddian Hernández.
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from unicodedata import normalize, combining

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from backend.modelos import Abono, Cliente, Configuracion, DetalleVenta, Producto, Venta
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError
from backend.servicios.jornada import exigir_dia_abierto
from backend.servicios.servicio_productos import descontar_existencia

DEUDA = text("select saldo from colmado.vista_saldos_clientes where id_cliente = :id")


def dinero(monto):
    return f"RD${monto:,.2f}"


def configuracion(db, clave):
    return db.get(Configuracion, clave).valor


def saldo_cliente(db, cliente_id):
    return db.scalar(DEUDA, {"id": cliente_id}) or Decimal(0)


def buscar_cliente(db, cliente_id, bloquear=False, lectura=False):
    consulta = select(Cliente).where(Cliente.id_cliente == cliente_id)
    if bloquear:
        consulta = consulta.with_for_update(read=lectura)
    cliente = db.scalar(consulta)
    if cliente is None:
        raise NoEncontradoError(f"No existe el cliente {cliente_id}.")
    return cliente


def cliente_dict(cliente, saldo):
    return {
        "idCliente": cliente.id_cliente, "nombre": cliente.nombre, "cedula": cliente.cedula,
        "telefono": cliente.telefono, "direccion": cliente.direccion, "activo": cliente.activo,
        "fechaRegistro": cliente.fecha_registro, "limiteCredito": cliente.limite_credito,
        "saldo": saldo, "disponible": max(0, cliente.limite_credito - saldo),
    }


def listar_clientes(db, buscar):
    consulta = select(Cliente)
    if buscar and buscar.strip():
        termino = buscar.strip().lower()
        sin_tildes = "".join(c for c in normalize("NFD", termino) if not combining(c))
        nombre = func.translate(func.lower(Cliente.nombre), "áéíóúüñ", "aeiouun")
        consulta = consulta.where(or_(
            nombre.contains(sin_tildes, autoescape=True),
            Cliente.telefono.contains(termino, autoescape=True),
            Cliente.cedula.contains(termino, autoescape=True),
        ))
    saldos = dict(db.execute(text("select id_cliente, saldo from colmado.vista_saldos_clientes")).all())
    return [cliente_dict(c, saldos.get(c.id_cliente, 0)) for c in db.scalars(consulta.order_by(Cliente.nombre))]


def guardar_cliente(db, datos, cliente_id=None):
    valores = {k: (v.strip() or None) if isinstance(v, str) else v for k, v in datos.items()}
    if len(valores["nombre"] or "") < 2:
        raise ErrorNegocio("El nombre debe tener entre 2 y 100 caracteres.")
    if cliente_id is None:
        cliente = Cliente(limite_credito=Decimal(configuracion(db, "limite_credito_inicial")))
        db.add(cliente)
    else:
        cliente = buscar_cliente(db, cliente_id, bloquear=True)
    for campo, valor in valores.items():
        if campo != "activo" or valor is not None:
            setattr(cliente, campo, valor)
    db.flush()
    respuesta = cliente_dict(cliente, saldo_cliente(db, cliente.id_cliente))
    db.commit()
    return respuesta


def cambiar_limite(db, cliente_id, limite):
    cliente = buscar_cliente(db, cliente_id, bloquear=True)
    anterior = cliente.limite_credito
    cliente.limite_credito = limite
    saldo = saldo_cliente(db, cliente_id)
    aviso = None
    if saldo > limite:
        aviso = f"El cliente debe {dinero(saldo)}, más que su nuevo límite; no podrá fiar hasta que abone."
    db.commit()
    return {
        "idCliente": cliente_id, "limiteAnterior": anterior, "limiteNuevo": limite,
        "saldo": saldo, "disponible": max(0, limite - saldo), "aviso": aviso,
    }


def registrar_venta(db: Session, cliente_id, vendedor, pedido, nota, autorizador):
    fecha = exigir_dia_abierto(db)
    cliente = buscar_cliente(db, cliente_id, bloquear=True)
    if not cliente.activo:
        raise ErrorNegocio(f"{cliente.nombre} está inactivo y no puede recibir fiado.", "CLIENTE_INACTIVO", 409)

    productos = {
        p.id_producto: p for p in db.scalars(
            select(Producto).where(Producto.id_producto.in_(pedido)).order_by(Producto.id_producto).with_for_update()
        )
    }
    lineas = []
    for producto_id, cantidad in sorted(pedido.items()):
        producto = productos.get(producto_id)
        if producto is None or not producto.activo:
            raise NoEncontradoError(f"No existe o no está activo el producto {producto_id}.")
        if producto.existencia < cantidad:
            raise ErrorNegocio(
                f"No hay suficiente {producto.nombre}: hay {producto.existencia} y se piden {cantidad}.",
                "SIN_EXISTENCIA", 409,
            )
        lineas.append({
            "idProducto": producto_id, "producto": producto.nombre, "cantidad": cantidad,
            "precioUnitario": producto.precio_venta, "subtotal": producto.precio_venta * cantidad,
        })

    total = sum(linea["subtotal"] for linea in lineas)
    saldo = saldo_cliente(db, cliente_id)
    nuevo = saldo + total
    excede = nuevo > cliente.limite_credito
    if excede and autorizador is None:
        raise ErrorNegocio(
            f"Límite de crédito excedido: {cliente.nombre} debe {dinero(saldo)} y su límite es "
            f"{dinero(cliente.limite_credito)}. Con esta venta quedaría en {dinero(nuevo)}. "
            "Solo el dueño puede autorizar la excepción.", "LIMITE_EXCEDIDO", 409,
        )
    dias = int(configuracion(db, "dias_para_atraso"))
    _, en_atraso, dias_sin_pagar, _ = evaluar_atraso(historial(db, cliente_id), dias)
    aviso = f"El cliente lleva {dias_sin_pagar} días sin abonar." if en_atraso else None
    venta = Venta(
        tipo="fiado", id_cliente=cliente_id, id_usuario=vendedor, total=total, nota=nota, fecha=fecha,
        excede_limite=excede, autorizada_por=autorizador if excede else None,
    )
    db.add(venta)
    db.flush()
    for linea in lineas:
        pid = linea["idProducto"]
        db.add(DetalleVenta(
            id_venta=venta.id_venta, id_producto=pid, cantidad=linea["cantidad"],
            precio_unitario=linea["precioUnitario"], costo_unitario=productos[pid].precio_compra,
            subtotal=linea["subtotal"],
        ))
        descontar_existencia(db, productos[pid], linea["cantidad"])
    db.commit()
    return {
        "idVenta": venta.id_venta, "idCliente": cliente_id, "cliente": cliente.nombre,
        "fecha": venta.fecha, "total": total, "saldoAnterior": saldo, "saldoNuevo": nuevo,
        "limiteCredito": cliente.limite_credito, "disponible": max(0, cliente.limite_credito - nuevo),
        "excedeLimite": excede, "autorizadaPor": venta.autorizada_por, "aviso": aviso, "productos": lineas,
    }


def registrar_abono(db, cliente_id, usuario, monto, nota):
    fecha = exigir_dia_abierto(db)
    cliente = buscar_cliente(db, cliente_id, bloquear=True)
    if monto <= 0 or monto != monto.quantize(Decimal("0.01")):
        raise ErrorNegocio("El abono debe ser mayor que cero y tener hasta dos decimales.", "ABONO_INVALIDO")
    saldo = saldo_cliente(db, cliente_id)
    if saldo <= 0:
        raise ErrorNegocio(f"{cliente.nombre} no tiene saldo pendiente.", "ABONO_INVALIDO")
    if monto > saldo:
        raise ErrorNegocio(f"El abono ({dinero(monto)}) es mayor que el saldo ({dinero(saldo)}).", "ABONO_INVALIDO")
    abono = Abono(id_cliente=cliente_id, id_usuario=usuario, monto=monto, nota=nota, fecha=fecha)
    db.add(abono)
    db.flush()
    db.commit()
    return {
        "idAbono": abono.id_abono, "idCliente": cliente_id, "cliente": cliente.nombre,
        "fecha": abono.fecha, "saldoAnterior": saldo, "monto": monto,
        "saldoNuevo": saldo - monto, "cuentaSaldada": saldo == monto,
    }


def movimientos_por_cliente(db, cliente_id=None):
    ventas = select(Venta.id_cliente, Venta.fecha, Venta.id_venta, Venta.total.label("monto")).where(Venta.tipo == "fiado")
    abonos = select(Abono.id_cliente, Abono.fecha, Abono.id_abono, Abono.monto)
    if cliente_id is not None:
        ventas = ventas.where(Venta.id_cliente == cliente_id)
        abonos = abonos.where(Abono.id_cliente == cliente_id)
    movimientos = defaultdict(list)
    for tipo, consulta in (("fiado", ventas), ("abono", abonos)):
        for cliente, fecha, referencia, monto in db.execute(consulta):
            movimientos[cliente].append({"fecha": fecha, "tipo": tipo, "idReferencia": referencia, "monto": monto})
    for items in movimientos.values():
        items.sort(key=lambda m: (m["fecha"], m["tipo"] == "abono", m["idReferencia"]))
    return movimientos


def historial(db, cliente_id):
    return movimientos_por_cliente(db, cliente_id)[cliente_id]


def evaluar_atraso(movimientos, limite):
    saldo = Decimal(0)
    primera_deuda = ultimo_abono = None
    for movimiento in movimientos:
        if movimiento["tipo"] == "fiado":
            if saldo <= 0:
                primera_deuda = movimiento["fecha"]
            saldo += movimiento["monto"]
        else:
            saldo -= movimiento["monto"]
            ultimo_abono = movimiento["fecha"]
            if saldo <= 0:
                primera_deuda = None
    if saldo <= 0:
        return Decimal(0), False, None, None
    referencia = max(f for f in (primera_deuda, ultimo_abono) if f is not None)
    dias = (datetime.now(timezone.utc) - referencia).days
    return saldo, dias > limite, dias, referencia


def estado_cuenta(db, cliente_id):
    cliente = buscar_cliente(db, cliente_id, bloquear=True, lectura=True)
    movimientos = historial(db, cliente_id)
    dias_limite = int(configuracion(db, "dias_para_atraso"))
    _, en_atraso, dias, referencia = evaluar_atraso(movimientos, dias_limite)
    productos = defaultdict(list)
    filas = db.execute(
        select(DetalleVenta.id_venta, DetalleVenta.cantidad, Producto.nombre)
        .join(Venta, Venta.id_venta == DetalleVenta.id_venta)
        .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
        .where(Venta.id_cliente == cliente_id, Venta.tipo == "fiado").order_by(DetalleVenta.id_detalle_venta)
    )
    for venta, cantidad, nombre in filas:
        productos[venta].append(f"{cantidad} x {nombre}")
    excepciones = set(db.scalars(select(Venta.id_venta).where(
        Venta.id_cliente == cliente_id, Venta.tipo == "fiado", Venta.excede_limite
    )))
    notas = dict(db.execute(select(Abono.id_abono, Abono.nota).where(Abono.id_cliente == cliente_id)).all())
    total_fiado = total_abonado = Decimal(0)
    for mov in movimientos:
        identificador = mov["idReferencia"]
        if mov["tipo"] == "fiado":
            total_fiado += mov["monto"]
            mov["descripcion"] = ", ".join(productos[identificador])
            if identificador in excepciones:
                mov["descripcion"] += " (excepción autorizada por el dueño)"
        else:
            total_abonado += mov["monto"]
            nota = (notas.get(identificador) or "").strip()
            mov["descripcion"] = f"Abono: {nota}" if nota else "Abono"
        mov["saldoDespues"] = total_fiado - total_abonado
    saldo = total_fiado - total_abonado
    return {
        "cliente": cliente_dict(cliente, saldo), "totalFiado": total_fiado, "totalAbonado": total_abonado,
        "excedeLimite": saldo > cliente.limite_credito, "enAtraso": en_atraso, "diasSinPagar": dias,
        "fechaReferencia": referencia, "diasParaAtraso": dias_limite, "movimientos": movimientos,
    }


def atrasados(db):
    dias_limite = int(configuracion(db, "dias_para_atraso"))
    clientes = {c.id_cliente: c for c in db.scalars(select(Cliente))}
    resultado = []
    total = Decimal(0)
    for identificador, movimientos in movimientos_por_cliente(db).items():
        saldo, en_atraso, dias, referencia = evaluar_atraso(movimientos, dias_limite)
        total += saldo
        if en_atraso:
            cliente = clientes[identificador]
            resultado.append({
                "idCliente": identificador, "nombre": cliente.nombre, "telefono": cliente.telefono,
                "saldo": saldo, "fechaReferencia": referencia, "diasSinPagar": dias,
                "mensajeRecordatorio": (
                    f"Saludos, {cliente.nombre}. Tiene un balance pendiente de {dinero(saldo)} en el colmado. "
                    f"Han pasado {dias} días sin abonar a su cuenta. ¡Gracias por preferirnos!"
                ),
            })
    return {
        "diasParaAtraso": dias_limite, "cantidadAtrasados": len(resultado),
        "totalEnAtraso": sum(c["saldo"] for c in resultado), "totalEnLaCalle": total,
        "clientes": sorted(resultado, key=lambda c: (-c["diasSinPagar"], c["idCliente"])),
    }


def saldo_en_la_calle(db):
    total, clientes = db.execute(text(
        "select coalesce(sum(saldo), 0), count(*) from colmado.vista_saldos_clientes where saldo > 0"
    )).one()
    return {"totalEnLaCalle": total, "clientesConSaldo": clientes, "fechaConsulta": datetime.now(timezone.utc)}
