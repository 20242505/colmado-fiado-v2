# Responsable: Miguelangel. Endpoints de proveedores, compras y pagos a proveedor.
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.datos import obtener_db
from app.servicios import excepciones as ex
from app.servicios import servicio_proveedores as servicio

router = APIRouter(prefix="/proveedores", tags=["Proveedores, Compras y Pagos"])


class ProveedorCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    contacto: str | None = Field(default=None, max_length=100)
    telefono: str | None = Field(default=None, max_length=20)


class ProveedorUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    contacto: str | None = Field(default=None, max_length=100)
    telefono: str | None = Field(default=None, max_length=20)


class DetalleCompraItem(BaseModel):
    producto_id: int
    cantidad: int = Field(..., gt=0)
    costo_unitario: float = Field(..., gt=0)


class CompraCreate(BaseModel):
    usuario_id: int
    fecha_vencimiento: date | None = None
    items: list[DetalleCompraItem] = Field(..., min_length=1)


class PagoProveedorCreate(BaseModel):
    usuario_id: int
    compra_id: int
    monto: float = Field(..., gt=0)
    nota: str | None = Field(default=None, max_length=250)


def _proveedor_a_dict(p):
    return {
        "id_proveedor": p.id_proveedor,
        "nombre": p.nombre,
        "contacto": p.contacto,
        "telefono": p.telefono,
        "activo": p.activo,
    }


def _compra_a_dict(c):
    return {
        "id_compra": c.id_compra,
        "id_proveedor": c.id_proveedor,
        "id_usuario": c.id_usuario,
        "fecha": c.fecha,
        "total": float(c.total),
        "estado_pago": c.estado_pago,
        "fecha_vencimiento": c.fecha_vencimiento,
    }


# --- CRUD Proveedores ---
@router.post("", status_code=status.HTTP_201_CREATED)
def crear_proveedor(payload: ProveedorCreate, db: Session = Depends(obtener_db)):
    proveedor = servicio.crear_proveedor(db, payload.nombre, payload.contacto, payload.telefono)
    return _proveedor_a_dict(proveedor)


@router.get("")
def listar_proveedores(db: Session = Depends(obtener_db)):
    return {"data": [_proveedor_a_dict(p) for p in servicio.listar_proveedores(db)]}


@router.get("/{proveedor_id}")
def obtener_proveedor(proveedor_id: int, db: Session = Depends(obtener_db)):
    try:
        proveedor = servicio.obtener_proveedor(db, proveedor_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _proveedor_a_dict(proveedor)


@router.put("/{proveedor_id}")
def actualizar_proveedor(proveedor_id: int, payload: ProveedorUpdate, db: Session = Depends(obtener_db)):
    try:
        proveedor = servicio.actualizar_proveedor(
            db, proveedor_id, nombre=payload.nombre, contacto=payload.contacto, telefono=payload.telefono
        )
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _proveedor_a_dict(proveedor)


@router.delete("/{proveedor_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_proveedor(proveedor_id: int, db: Session = Depends(obtener_db)):
    try:
        servicio.eliminar_proveedor(db, proveedor_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return None


# --- Compras (aumentan stock) ---
@router.post("/{proveedor_id}/compras", status_code=status.HTTP_201_CREATED)
def registrar_compra(proveedor_id: int, payload: CompraCreate, db: Session = Depends(obtener_db)):
    """
    Registra una compra al proveedor con su detalle y aumenta el stock de los productos
    dentro de la misma transacción.
    """
    try:
        compra = servicio.registrar_compra(
            db, proveedor_id, payload.usuario_id,
            items=[item.model_dump() for item in payload.items],
            fecha_vencimiento=payload.fecha_vencimiento,
        )
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ex.ReglaNegocioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _compra_a_dict(compra)


@router.get("/{proveedor_id}/compras")
def listar_compras_proveedor(proveedor_id: int, db: Session = Depends(obtener_db)):
    try:
        compras = servicio.listar_compras_proveedor(db, proveedor_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"proveedor_id": proveedor_id, "data": [_compra_a_dict(c) for c in compras]}


# --- Pagos a proveedor ---
@router.post("/{proveedor_id}/pagos", status_code=status.HTTP_201_CREATED)
def registrar_pago_proveedor(proveedor_id: int, payload: PagoProveedorCreate, db: Session = Depends(obtener_db)):
    """
    Registra un pago realizado al proveedor y actualiza el estado de pago de la compra
    (parcial o pagada).
    """
    try:
        pago = servicio.registrar_pago_proveedor(
            db, proveedor_id, payload.usuario_id, payload.compra_id, payload.monto, payload.nota
        )
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ex.ReglaNegocioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "id_pago_proveedor": pago.id_pago_proveedor,
        "id_compra": pago.id_compra,
        "monto": float(pago.monto),
        "nota": pago.nota,
    }
