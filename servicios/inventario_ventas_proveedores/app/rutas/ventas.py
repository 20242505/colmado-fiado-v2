# Responsable: Miguelangel. Endpoints de ventas de contado (no fiado; eso es Fiado.Api).
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.datos import obtener_db
from app.servicios import excepciones as ex
from app.servicios import servicio_ventas as servicio

router = APIRouter(prefix="/ventas", tags=["Ventas de Contado"])


class DetalleVentaItem(BaseModel):
    producto_id: int
    cantidad: int = Field(..., gt=0)
    precio_unitario: float | None = Field(default=None, gt=0)


class VentaContadoCreate(BaseModel):
    usuario_id: int
    observacion: str | None = Field(default=None, max_length=250)
    items: list[DetalleVentaItem] = Field(..., min_length=1)


def _venta_a_dict(venta):
    return {
        "id_venta": venta.id_venta,
        "fecha": venta.fecha,
        "tipo": venta.tipo,
        "id_usuario": venta.id_usuario,
        "total": float(venta.total),
        "nota": venta.nota,
    }


@router.post("/contado", status_code=status.HTTP_201_CREATED)
def registrar_venta_contado(payload: VentaContadoCreate, db: Session = Depends(obtener_db)):
    """
    Registra una venta de contado con su detalle y descuenta el stock de cada producto
    dentro de la misma transacción.
    """
    try:
        venta = servicio.registrar_venta_contado(
            db, usuario_id=payload.usuario_id,
            items=[item.model_dump() for item in payload.items],
            observacion=payload.observacion,
        )
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ex.ReglaNegocioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _venta_a_dict(venta)


@router.get("")
def listar_ventas(db: Session = Depends(obtener_db)):
    return {"data": [_venta_a_dict(v) for v in servicio.listar_ventas(db)]}


@router.get("/{venta_id}")
def obtener_venta(venta_id: int, db: Session = Depends(obtener_db)):
    try:
        venta = servicio.obtener_venta(db, venta_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _venta_a_dict(venta)
