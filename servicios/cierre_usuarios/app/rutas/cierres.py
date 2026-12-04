# Responsable: Pedro Eusebio. Endpoints de cierre diario y gastos.
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.datos import get_db
from app.servicios import servicio_cierre

router = APIRouter(tags=["Cierre diario y gastos"])

Dinero = Field(gt=0, max_digits=12, decimal_places=2)


class GastoDto(BaseModel):
    id_usuario: int
    descripcion: str = Field(min_length=1, max_length=200)
    tipo: Literal["negocio", "casa"] = "negocio"
    monto: Decimal = Dinero


class CierreDto(BaseModel):
    id_usuario: int = Field(description="Debe ser dueño")
    fecha: date
    efectivo_contado: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    observaciones: str | None = Field(default=None, max_length=250)


@router.get("/cierres/resumen")
def resumen(fecha: date | None = None, db: Session = Depends(get_db)):
    """Lo que se lleva del día (hora de RD). Si ya se cerró, trae también el cierre guardado."""
    return servicio_cierre.calcular_resumen(db, fecha or servicio_cierre.hoy_rd())


@router.post("/cierres", status_code=201)
def cerrar_dia(datos: CierreDto, db: Session = Depends(get_db)):
    return servicio_cierre.cerrar_dia(db, datos.id_usuario, datos.fecha, datos.efectivo_contado,
                                      datos.observaciones)


@router.post("/gastos", status_code=201)
def registrar_gasto(datos: GastoDto, db: Session = Depends(get_db)):
    return servicio_cierre.registrar_gasto(db, datos.id_usuario, datos.descripcion, datos.tipo, datos.monto)
