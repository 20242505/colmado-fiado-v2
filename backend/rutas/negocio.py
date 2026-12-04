from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from backend.datos import get_db
from backend.modelos import Producto, Venta
from backend.servicios.jornada import ZONA_RD, hoy_rd
from backend.servicios.servicio_cierre import calcular_resumen
from backend.servicios.servicio_fiado import saldo_en_la_calle

router = APIRouter(tags=["Administración"])


@router.get("/negocio/resumen")
def panel(db: Session = Depends(get_db)):
    hoy = hoy_rd()
    resumen = calcular_resumen(db, hoy)
    deuda = saldo_en_la_calle(db)
    dias = [hoy - timedelta(days=n) for n in range(6, -1, -1)]
    inicio = datetime.combine(dias[0], time.min, ZONA_RD)
    dia_venta = cast(func.timezone(ZONA_RD.key, Venta.fecha), Date)
    ventas = dict(db.execute(select(dia_venta, func.sum(Venta.total)).where(
        Venta.fecha >= inicio,
    ).group_by(dia_venta)).all())
    condicion_stock = Producto.activo & (Producto.existencia <= Producto.existencia_minima)
    alertas = db.scalars(select(Producto).where(condicion_stock)
                        .order_by(Producto.existencia, Producto.nombre).limit(8)).all()
    cantidad_alertas = db.scalar(select(func.count(Producto.id_producto)).where(condicion_stock))
    return {
        "ventas": {"contado": resumen["ventas_contado"], "credito": resumen["ventas_fiado"],
                   "cantidad": resumen["cantidad_ventas"]},
        "caja": {"esperado": resumen["efectivo_esperado"], "cerrada": resumen["cierre"] is not None},
        "cuentas": {"saldo": deuda["totalEnLaCalle"], "clientes": deuda["clientesConSaldo"]},
        "stock": {"alertas": cantidad_alertas, "productos": [
            {"nombre": p.nombre, "existencia": p.existencia, "minimo": p.existencia_minima} for p in alertas
        ]},
        "semana": [{"fecha": dia, "total": ventas.get(dia, 0)} for dia in dias],
    }
