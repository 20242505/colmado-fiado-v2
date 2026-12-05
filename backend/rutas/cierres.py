# Responsable: Pedro Eusebio. Endpoints de cierre diario y gastos.
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, dueno_actual
from backend.datos import get_db
from backend.servicios import servicio_cierre
from backend.servicios.idempotencia import ClaveOperacion, ejecutar

router = APIRouter(tags=["Cierre diario y gastos"])

Dinero = Field(gt=0, max_digits=12, decimal_places=2)


class GastoDto(BaseModel):
    descripcion: str = Field(min_length=1, max_length=200)
    tipo: Literal["negocio", "casa"] = "negocio"
    monto: Decimal = Dinero


class CierreDto(BaseModel):
    fecha: date
    efectivo_contado: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    observaciones: str | None = Field(default=None, max_length=250)


@router.get("/cierres/resumen")
def resumen(fecha: date | None = None, db: Session = Depends(get_db)):
    """Lo que se lleva del día (hora de RD). Si ya se cerró, trae también el cierre guardado."""
    return servicio_cierre.calcular_resumen(db, fecha or servicio_cierre.hoy_rd())


@router.post("/cierres", status_code=201)
def cerrar_dia(datos: CierreDto, db: Session = Depends(get_db), dueno: UsuarioActual = Depends(dueno_actual),
               clave: ClaveOperacion = None):
    return ejecutar(db, dueno, "cierre", clave, datos.model_dump(mode="json"),
                    lambda: servicio_cierre.cerrar_dia(
                        db, dueno.id_usuario, datos.fecha, datos.efectivo_contado, datos.observaciones,
                    ))


@router.post("/gastos", status_code=201)
def registrar_gasto(datos: GastoDto, db: Session = Depends(get_db), usuario: UsuarioActual = Depends(dueno_actual),
                    clave: ClaveOperacion = None):
    return ejecutar(db, usuario, "gasto", clave, datos.model_dump(mode="json"),
                    lambda: servicio_cierre.registrar_gasto(db, usuario.id_usuario, datos.descripcion, datos.tipo, datos.monto))
