from decimal import Decimal

from sqlalchemy import case, func, select

from backend.modelos import AsientoContable, CuentaContable, DetalleAsiento
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError
from backend.servicios.jornada import hoy_rd

LIQUIDAS = {"caja", "banco", "billetera"}
DEUDAS = {"tarjeta", "prestamo"}
CLASES_DEUDORAS = {"activo", "costo", "gasto"}
CERO = Decimal("0.00")


def bloquear_diario(db, negocio_id):
    db.execute(select(func.pg_advisory_xact_lock(65003, negocio_id)))


def fecha_valida(fecha):
    if fecha > hoy_rd():
        raise ErrorNegocio("La fecha no puede ser futura.", "FECHA_INVALIDA")


def crear_cuenta(db, actor, datos):
    fecha_valida(datos.fecha_apertura)
    tipo = datos.tipo_financiero
    if tipo in LIQUIDAS and datos.clase != "activo" or tipo in DEUDAS and datos.clase != "pasivo":
        raise ErrorNegocio("El tipo de cuenta no corresponde a su clase.")
    if datos.limite_credito is not None and tipo != "tarjeta":
        raise ErrorNegocio("El límite de crédito corresponde a una tarjeta.")
    cuenta = CuentaContable(negocio_id=actor.negocio_id, **datos.model_dump())
    db.add(cuenta)
    db.flush()
    return cuenta


def apertura_diario(db, negocio_id):
    return db.scalar(select(AsientoContable).where(
        AsientoContable.negocio_id == negocio_id, AsientoContable.tipo == "apertura",
    ))


def obtener_cuentas(db, negocio_id, ids, fecha):
    cuentas = {c.id_cuenta: c for c in db.scalars(select(CuentaContable).where(
        CuentaContable.negocio_id == negocio_id, CuentaContable.id_cuenta.in_(ids), CuentaContable.activa,
    ))}
    if cuentas.keys() != set(ids):
        raise NoEncontradoError("Selecciona cuentas activas de este negocio.")
    if any(fecha < cuenta.fecha_apertura for cuenta in cuentas.values()):
        raise ErrorNegocio("El movimiento es anterior a la apertura de una de sus cuentas.", "FECHA_INVALIDA")
    return cuentas


def publicar(db, actor, tipo, fecha, descripcion, referencia, partidas, reversion_de=None):
    if len(partidas) < 2 or sum(p[1] - p[2] for p in partidas) != 0:
        raise ErrorNegocio("El total de débitos y créditos debe coincidir.", "ASIENTO_DESCUADRADO")
    asiento = AsientoContable(negocio_id=actor.negocio_id, tipo=tipo, fecha=fecha,
                             descripcion=descripcion, referencia=referencia, usuario_id=actor.id_usuario,
                             reversion_de=reversion_de)
    db.add(asiento)
    db.flush()
    db.add_all(DetalleAsiento(negocio_id=actor.negocio_id, asiento_id=asiento.id_asiento,
                              cuenta_id=id_cuenta, debe=debe, haber=haber)
               for id_cuenta, debe, haber in partidas)
    return asiento


def apertura(db, actor, datos):
    fecha_valida(datos.fecha)
    bloquear_diario(db, actor.negocio_id)
    if apertura_diario(db, actor.negocio_id):
        raise ErrorNegocio("Ya existe una apertura. Registra las correcciones como ajustes autorizados.", "APERTURA_EXISTENTE", 409)
    ids = [p.cuenta_id for p in datos.partidas]
    if len(ids) != len(set(ids)):
        raise ErrorNegocio("Usa cada cuenta una sola vez en la apertura.")
    cuentas = obtener_cuentas(db, actor.negocio_id, ids, datos.fecha)
    if any(c.clase in {"ingreso", "costo", "gasto"} for c in cuentas.values()):
        raise ErrorNegocio("La apertura admite activos, pasivos y patrimonio.")
    if not any(c.clase == "patrimonio" for c in cuentas.values()):
        raise ErrorNegocio("Incluye la contrapartida de patrimonio de la apertura.")
    return publicar(db, actor, "apertura", datos.fecha, datos.descripcion, datos.referencia,
                    [(p.cuenta_id, p.debe, p.haber) for p in datos.partidas])


def registrar(db, actor, datos):
    fecha_valida(datos.fecha)
    bloquear_diario(db, actor.negocio_id)
    inicio = apertura_diario(db, actor.negocio_id)
    if inicio is None or datos.fecha < inicio.fecha:
        raise ErrorNegocio("Registra primero el corte de apertura y elige una fecha igual o posterior.",
                           "APERTURA_REQUERIDA", 409)
    if datos.debito_id == datos.credito_id:
        raise ErrorNegocio("Selecciona dos cuentas diferentes.")
    cuentas = obtener_cuentas(db, actor.negocio_id, [datos.debito_id, datos.credito_id], datos.fecha)
    debito, credito = cuentas[datos.debito_id], cuentas[datos.credito_id]
    debito_liquido, credito_liquido = debito.tipo_financiero in LIQUIDAS, credito.tipo_financiero in LIQUIDAS
    es_valido = {
        "transferencia": debito_liquido and credito_liquido,
        "ingreso": debito_liquido and credito.clase == "ingreso",
        "egreso": debito.clase in {"costo", "gasto"} and credito_liquido,
        "aporte": debito_liquido and credito.clase == "patrimonio",
        "retiro": debito.clase == "patrimonio" and credito_liquido,
        "desembolso": debito_liquido and credito.tipo_financiero in DEUDAS,
        "pago_deuda": debito.tipo_financiero in DEUDAS and credito_liquido,
    }
    if not es_valido[datos.tipo]:
        raise ErrorNegocio("Las cuentas seleccionadas no corresponden al movimiento.", "CUENTAS_INVALIDAS")
    return publicar(db, actor, datos.tipo, datos.fecha, datos.descripcion, datos.referencia, [
        (datos.debito_id, datos.monto, CERO), (datos.credito_id, CERO, datos.monto),
    ])


def revertir(db, actor, id_asiento, datos):
    fecha_valida(datos.fecha)
    bloquear_diario(db, actor.negocio_id)
    original = db.scalar(select(AsientoContable).where(
        AsientoContable.negocio_id == actor.negocio_id, AsientoContable.id_asiento == id_asiento,
    ))
    if original is None:
        raise NoEncontradoError("Movimiento financiero no encontrado.")
    if original.tipo in {"apertura", "reversion"} or datos.fecha < original.fecha:
        raise ErrorNegocio("Selecciona un movimiento ordinario y una fecha igual o posterior a su registro.",
                           "REVERSION_INVALIDA", 409)
    if db.scalar(select(AsientoContable.id_asiento).where(
        AsientoContable.negocio_id == actor.negocio_id, AsientoContable.reversion_de == id_asiento,
    )) is not None:
        raise ErrorNegocio("Este movimiento ya fue revertido.", "YA_REVERTIDO", 409)
    partidas = db.execute(select(DetalleAsiento.cuenta_id, DetalleAsiento.haber, DetalleAsiento.debe).where(
        DetalleAsiento.negocio_id == actor.negocio_id, DetalleAsiento.asiento_id == id_asiento,
    ).order_by(DetalleAsiento.cuenta_id)).all()
    return publicar(db, actor, "reversion", datos.fecha, datos.descripcion, datos.referencia, partidas, id_asiento)


def saldos(db, negocio_id, fecha):
    neto = DetalleAsiento.debe - DetalleAsiento.haber
    montos = select(DetalleAsiento.cuenta_id, func.sum(neto).label("saldo"),
                    func.sum(case((AsientoContable.tipo == "apertura", neto), else_=CERO)).label("inicial")
                    ).join(AsientoContable, AsientoContable.id_asiento == DetalleAsiento.asiento_id).where(
        DetalleAsiento.negocio_id == negocio_id, AsientoContable.fecha <= fecha,
    ).group_by(DetalleAsiento.cuenta_id).subquery()
    return db.execute(select(CuentaContable, func.coalesce(montos.c.saldo, CERO),
                             func.coalesce(montos.c.inicial, CERO)).outerjoin(
        montos, montos.c.cuenta_id == CuentaContable.id_cuenta,
    ).where(CuentaContable.negocio_id == negocio_id, CuentaContable.fecha_apertura <= fecha
            ).order_by(CuentaContable.codigo)).all()


def movimientos(db, negocio_id, desde, hasta, tipo, cuenta_id, anterior, limite):
    consulta = select(AsientoContable).where(
        AsientoContable.negocio_id == negocio_id, AsientoContable.fecha <= hasta,
    )
    if desde:
        consulta = consulta.where(AsientoContable.fecha >= desde)
    if tipo:
        consulta = consulta.where(AsientoContable.tipo == tipo)
    if cuenta_id:
        consulta = consulta.where(select(DetalleAsiento.id_detalle).where(
            DetalleAsiento.negocio_id == negocio_id, DetalleAsiento.asiento_id == AsientoContable.id_asiento,
            DetalleAsiento.cuenta_id == cuenta_id,
        ).exists())
    if anterior:
        consulta = consulta.where(AsientoContable.id_asiento < anterior)
    filas = db.scalars(consulta.order_by(AsientoContable.id_asiento.desc()).limit(limite + 1)).all()
    ids = [fila.id_asiento for fila in filas[:limite]]
    partidas = {id_asiento: [] for id_asiento in ids}
    for partida in db.scalars(select(DetalleAsiento).where(
        DetalleAsiento.negocio_id == negocio_id, DetalleAsiento.asiento_id.in_(ids),
    ).order_by(DetalleAsiento.id_detalle)):
        partidas[partida.asiento_id].append(partida)
    siguiente = ids[-1] if len(filas) > limite else None
    return [(fila, partidas[fila.id_asiento]) for fila in filas[:limite]], siguiente
