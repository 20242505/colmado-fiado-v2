from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, select

from backend.modelos import CierreDiario
from backend.servicios.excepciones import ErrorNegocio

ZONA_RD = ZoneInfo("America/Santo_Domingo")


def hoy_rd():
    return datetime.now(ZONA_RD).date()


def del_dia(columna, fecha):
    inicio = datetime.combine(fecha, time.min, ZONA_RD)
    return and_(columna >= inicio, columna < inicio + timedelta(days=1))


def bloquear_dia(db, fecha):
    db.execute(select(func.pg_advisory_xact_lock(65001, fecha.toordinal())))


def exigir_dia_abierto(db):
    ahora = datetime.now(ZONA_RD)
    bloquear_dia(db, ahora.date())
    if db.scalar(select(CierreDiario.id_cierre).where(CierreDiario.fecha == ahora.date())) is not None:
        raise ErrorNegocio("La caja de hoy ya está cerrada.", "DIA_CERRADO", 409)
    return ahora
