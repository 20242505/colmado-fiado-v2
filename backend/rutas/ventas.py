# Responsable: Miguelangel. Endpoints de ventas de contado.
# Los errores de negocio los convierte main.py en {codigo, mensaje}.
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, usuario_actual
from backend.datos import get_db
from backend.servicios import servicio_ventas as servicio

router = APIRouter(prefix="/ventas", tags=["Ventas de Contado"])


class DetalleVentaItem(BaseModel):
    """El precio no se envía: el servicio usa el precio_venta guardado en la base."""
    producto_id: int
    cantidad: int = Field(..., gt=0)


class VentaContadoCreate(BaseModel):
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
def registrar_venta_contado(payload: VentaContadoCreate, db: Session = Depends(get_db),
                            vendedor: UsuarioActual = Depends(usuario_actual)):
    """
    Registra una venta de contado con su detalle y descuenta el stock de cada producto
    dentro de la misma transacción. Si un producto viene en varias líneas, se suman.
    """
    venta = servicio.registrar_venta_contado(
        db, usuario_id=vendedor.id_usuario,
        items=[item.model_dump() for item in payload.items],
        observacion=payload.observacion,
    )
    return _venta_a_dict(venta)


@router.get("")
def listar_ventas(db: Session = Depends(get_db)):
    return {"data": [_venta_a_dict(v) for v in servicio.listar_ventas(db)]}


@router.get("/{venta_id}")
def obtener_venta(venta_id: int, db: Session = Depends(get_db)):
    return _venta_a_dict(servicio.obtener_venta(db, venta_id))
