# Responsable: Pedro Eusebio. Cierre diario: ventas, fiado, abonos, gastos, ganancia y efectivo esperado.
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import Date, cast, func, literal_column
from sqlalchemy.orm import Session

from app.modelos import Abono, CierreDiario, DetalleVenta, Gasto, Producto, Venta
from app.servicios.excepciones import ErrorNegocio
from app.servicios.servicio_usuarios import exigir_dueno

CENTAVO = Decimal("0.01")
# Las fechas se guardan en UTC (SYSUTCDATETIME). República Dominicana es UTC-4 todo el año
# (sin horario de verano), así que el "día" del colmado va de 04:00 UTC a 04:00 UTC del día siguiente.
DESFASE_HORAS = -4
ZONA_RD = timezone(timedelta(hours=DESFASE_HORAS))


def hoy_rd() -> date:
    return datetime.now(ZONA_RD).date()


# Las fechas se mandan a SQL Server como texto 'AAAA-MM-DD': el driver ODBC viejo de Windows
# ("SQL Server") no sabe enviar un parámetro de tipo fecha, y así funciona con cualquier driver.
def _del_dia(columna, fecha: date):
    """Condición: la fecha UTC de la columna, pasada a hora de RD, cae en ese día."""
    return cast(func.dateadd(literal_column("HOUR"), DESFASE_HORAS, columna), Date) == fecha.isoformat()


def _suma(db: Session, columna, *filtros) -> Decimal:
    return Decimal(db.query(func.coalesce(func.sum(columna), 0)).filter(*filtros).scalar()).quantize(CENTAVO)


def a_datetime(valor) -> datetime:
    """El driver viejo devuelve DATETIME2 como texto; el nuevo, como datetime."""
    if isinstance(valor, str):
        valor = datetime.fromisoformat(valor[:26])
    return valor


def _hora_rd(fecha_utc) -> str:
    return a_datetime(fecha_utc).replace(tzinfo=timezone.utc).astimezone(ZONA_RD).strftime("%H:%M")


def calcular_resumen(db: Session, fecha: date) -> dict:
    ventas_contado = _suma(db, Venta.total, _del_dia(Venta.fecha, fecha), Venta.tipo == "contado")
    ventas_fiado = _suma(db, Venta.total, _del_dia(Venta.fecha, fecha), Venta.tipo == "fiado")
    cantidad_ventas = db.query(func.count(Venta.id_venta)).filter(_del_dia(Venta.fecha, fecha)).scalar()
    abonos = _suma(db, Abono.monto, _del_dia(Abono.fecha, fecha))

    # Costo de lo vendido = cantidad vendida x precio de compra del producto.
    costo = Decimal(db.query(func.coalesce(func.sum(DetalleVenta.cantidad * Producto.precio_compra), 0))
                    .join(Venta, Venta.id_venta == DetalleVenta.id_venta)
                    .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
                    .filter(_del_dia(Venta.fecha, fecha)).scalar()).quantize(CENTAVO)

    gastos = db.query(Gasto).filter(_del_dia(Gasto.fecha, fecha)).order_by(Gasto.fecha).all()
    total_gastos = sum((g.monto for g in gastos), Decimal("0")).quantize(CENTAVO)
    gastos_negocio = sum((g.monto for g in gastos if g.tipo == "negocio"), Decimal("0")).quantize(CENTAVO)

    # Ganancia del negocio: lo vendido (contado + fiado) menos lo que costó y menos gastos del negocio.
    # Lo que se saca "para la casa" no es gasto del negocio: baja la caja pero no la ganancia.
    ganancia = ventas_contado + ventas_fiado - costo - gastos_negocio
    # En la caja entra el contado y los abonos; sale todo gasto pagado de la caja (negocio o casa).
    # El fiado no entra a la caja ese día.
    efectivo_esperado = ventas_contado + abonos - total_gastos

    cierre = db.query(CierreDiario).filter(CierreDiario.fecha == fecha.isoformat()).one_or_none()
    return {
        "fecha": fecha.isoformat(),
        "ventas_contado": ventas_contado,
        "ventas_fiado": ventas_fiado,
        "cantidad_ventas": cantidad_ventas,
        "abonos": abonos,
        "costo_mercancia": costo,
        "total_gastos": total_gastos,
        "gastos_negocio": gastos_negocio,
        "ganancia": ganancia,
        "efectivo_esperado": efectivo_esperado,
        "gastos": [{"id_gasto": g.id_gasto, "descripcion": g.descripcion, "tipo": g.tipo,
                    "monto": g.monto, "hora": _hora_rd(g.fecha)} for g in gastos],
        "cierre": None if cierre is None else {
            "id_cierre": cierre.id_cierre,
            "efectivo_contado": cierre.efectivo_contado,
            "diferencia": cierre.diferencia,
            "observaciones": cierre.observaciones,
            "id_usuario": cierre.id_usuario,
        },
    }


def _validar_dia(fecha: date) -> None:
    if fecha > hoy_rd():
        raise ErrorNegocio("No se puede trabajar con un día que todavía no ha llegado.")


def registrar_gasto(db: Session, id_usuario: int, descripcion: str, tipo: str, monto: Decimal) -> dict:
    if db.query(CierreDiario).filter(CierreDiario.fecha == hoy_rd().isoformat()).count():
        raise ErrorNegocio("El día de hoy ya se cerró: no se pueden registrar más gastos.", "DIA_CERRADO", 409)
    gasto = Gasto(id_usuario=id_usuario, descripcion=descripcion.strip(), tipo=tipo, monto=monto)
    db.add(gasto)
    db.commit()  # usuario inexistente -> IntegrityError -> 400 REFERENCIA_INVALIDA (main.py)
    db.refresh(gasto)
    return {"id_gasto": gasto.id_gasto, "descripcion": gasto.descripcion, "tipo": gasto.tipo,
            "monto": gasto.monto, "hora": _hora_rd(gasto.fecha)}


def cerrar_dia(db: Session, id_usuario: int, fecha: date, efectivo_contado: Decimal,
               observaciones: str | None) -> dict:
    exigir_dueno(db, id_usuario, "cerrar el día")
    _validar_dia(fecha)
    if db.query(CierreDiario).filter(CierreDiario.fecha == fecha.isoformat()).count():
        raise ErrorNegocio("Ese día ya está cerrado.", "DIA_CERRADO", 409)

    r = calcular_resumen(db, fecha)
    db.add(CierreDiario(
        fecha=fecha.isoformat(), id_usuario=id_usuario,
        total_ventas_contado=r["ventas_contado"], total_ventas_fiado=r["ventas_fiado"],
        total_abonos=r["abonos"], total_gastos=r["total_gastos"], costo_mercancia=r["costo_mercancia"],
        ganancia=r["ganancia"], efectivo_esperado=r["efectivo_esperado"],
        efectivo_contado=efectivo_contado, diferencia=efectivo_contado - r["efectivo_esperado"],
        observaciones=(observaciones or "").strip() or None,
    ))
    db.commit()  # dos cierres a la vez del mismo día -> UNIQUE(fecha) -> 409 DUPLICADO
    return calcular_resumen(db, fecha)
