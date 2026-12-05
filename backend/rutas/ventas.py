# Responsable: Miguelangel. Endpoints de ventas de contado.
# Los errores de negocio los convierte main.py en {codigo, mensaje}.
from datetime import date
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, usuario_actual
from backend.datos import get_db
from backend.modelos import Cliente, Venta
from backend.servicios import servicio_ventas as servicio
from backend.servicios.catalogo import DatosLinea
from backend.servicios.idempotencia import ClaveOperacion, ejecutar
from backend.servicios.jornada import del_dia, hoy_rd

router = APIRouter(prefix="/ventas", tags=["Ventas de Contado"])


class DetalleVentaItem(DatosLinea):
    """El precio no se envía: el servicio usa el precio_venta guardado en la base."""
    producto_id: int = Field(gt=0)


class VentaContadoCreate(BaseModel):
    observacion: str | None = Field(default=None, max_length=250)
    items: list[DetalleVentaItem] = Field(..., min_length=1, max_length=200)


def _venta_a_dict(venta):
    return {
        "id_venta": venta.id_venta,
        "fecha": venta.fecha,
        "tipo": venta.tipo,
        "id_usuario": venta.id_usuario,
        "total": venta.total,
        "nota": venta.nota,
    }


@router.post("/contado", status_code=status.HTTP_201_CREATED)
def registrar_venta_contado(payload: VentaContadoCreate, db: Session = Depends(get_db),
                            vendedor: UsuarioActual = Depends(usuario_actual), clave: ClaveOperacion = None):
    """
    Registra una venta de contado con su detalle y descuenta el stock de cada producto
    dentro de la misma transacción. Si un producto viene en varias líneas, se suman.
    """
    return ejecutar(db, vendedor, "venta_contado", clave, payload.model_dump(mode="json"),
                    lambda: _venta_a_dict(servicio.registrar_venta_contado(
                        db, vendedor, payload.items, payload.observacion,
                    )))


@router.get("")
def listar_ventas(db: Session = Depends(get_db), vendedor: UsuarioActual = Depends(usuario_actual)):
    filtro = vendedor.id_usuario if vendedor.rol != "dueno" else None
    return {"data": [_venta_a_dict(v) for v in servicio.listar_ventas(db, filtro)]}


@router.get("/historial")
def historial(fecha: date | None = None, db: Session = Depends(get_db),
              vendedor: UsuarioActual = Depends(usuario_actual)):
    consulta = select(Venta, Cliente.nombre).outerjoin(
        Cliente, Cliente.id_cliente == Venta.id_cliente,
    ).where(del_dia(Venta.fecha, fecha or hoy_rd()))
    if vendedor.rol != "dueno":
        consulta = consulta.where(Venta.id_usuario == vendedor.id_usuario)
    filas = db.execute(consulta.order_by(Venta.fecha.desc(), Venta.id_venta.desc()).limit(201)).all()
    return {"data": [
        {"id": v.id_venta, "fecha": v.fecha, "tipo": "credito" if v.tipo == "fiado" else v.tipo,
         "cliente": nombre, "total": v.total, "nota": v.nota}
        for v, nombre in filas[:200]
    ], "hay_mas": len(filas) > 200}


@router.get("/{venta_id}")
def obtener_venta(venta_id: int, db: Session = Depends(get_db),
                  vendedor: UsuarioActual = Depends(usuario_actual)):
    filtro = vendedor.id_usuario if vendedor.rol != "dueno" else None
    return _venta_a_dict(servicio.obtener_venta(db, venta_id, filtro))
