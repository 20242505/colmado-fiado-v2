# Responsable: Miguelangel. Endpoints de proveedores, compras y pagos a proveedor.
# Los errores de negocio los convierte main.py en {codigo, mensaje}.
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, dueno_actual
from backend.datos import get_db
from backend.servicios.catalogo import CantidadPositiva
from backend.servicios.idempotencia import ClaveOperacion, ejecutar
from backend.modelos import PagoProveedor
from backend.servicios import servicio_proveedores as servicio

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
    cantidad: CantidadPositiva
    costo_unitario: CantidadPositiva
    unidad: str | None = Field(default=None, max_length=12)
    presentacion_id: int | None = Field(default=None, gt=0)


class CompraCreate(BaseModel):
    fecha_vencimiento: date | None = None
    items: list[DetalleCompraItem] = Field(..., min_length=1, max_length=200)


class PagoProveedorCreate(BaseModel):
    compra_id: int
    monto: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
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
        "total": c.total,
        "estado_pago": c.estado_pago,
        "fecha_vencimiento": c.fecha_vencimiento,
    }


# --- CRUD Proveedores ---
@router.post("", status_code=status.HTTP_201_CREATED)
def crear_proveedor(payload: ProveedorCreate, db: Session = Depends(get_db)):
    proveedor = servicio.crear_proveedor(db, payload.nombre, payload.contacto, payload.telefono)
    return _proveedor_a_dict(proveedor)


@router.get("")
def listar_proveedores(db: Session = Depends(get_db)):
    return {"data": [_proveedor_a_dict(p) for p in servicio.listar_proveedores(db)]}


@router.get("/{proveedor_id}")
def obtener_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    return _proveedor_a_dict(servicio.obtener_proveedor(db, proveedor_id))


@router.put("/{proveedor_id}")
def actualizar_proveedor(proveedor_id: int, payload: ProveedorUpdate, db: Session = Depends(get_db)):
    proveedor = servicio.actualizar_proveedor(
        db, proveedor_id, nombre=payload.nombre, contacto=payload.contacto, telefono=payload.telefono
    )
    return _proveedor_a_dict(proveedor)


@router.delete("/{proveedor_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    servicio.eliminar_proveedor(db, proveedor_id)
    return None


# --- Compras (aumentan stock) ---
@router.post("/{proveedor_id}/compras", status_code=status.HTTP_201_CREATED)
def registrar_compra(proveedor_id: int, payload: CompraCreate, db: Session = Depends(get_db),
                     dueno: UsuarioActual = Depends(dueno_actual), clave: ClaveOperacion = None):
    """
    Registra una compra al proveedor con su detalle y aumenta el stock de los productos
    dentro de la misma transacción.
    """
    return ejecutar(db, dueno, f"compra:{proveedor_id}", clave, payload.model_dump(mode="json"),
                    lambda: _compra_a_dict(servicio.registrar_compra(
                        db, proveedor_id, dueno, payload.items, payload.fecha_vencimiento,
                    )))


@router.get("/{proveedor_id}/compras")
def listar_compras_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    compras = servicio.listar_compras_proveedor(db, proveedor_id)
    pagado = dict(db.execute(select(PagoProveedor.id_compra, func.sum(PagoProveedor.monto)).where(
        PagoProveedor.id_compra.in_([c.id_compra for c in compras]),
    ).group_by(PagoProveedor.id_compra)).all())
    return {"proveedor_id": proveedor_id, "data": [
        {**_compra_a_dict(c), "saldo_pendiente": c.total - pagado.get(c.id_compra, 0)} for c in compras
    ]}


# --- Pagos a proveedor ---
@router.post("/{proveedor_id}/pagos", status_code=status.HTTP_201_CREATED)
def registrar_pago_proveedor(proveedor_id: int, payload: PagoProveedorCreate, db: Session = Depends(get_db),
                     dueno: UsuarioActual = Depends(dueno_actual), clave: ClaveOperacion = None):
    """
    Registra un pago realizado al proveedor y actualiza el estado de pago de la compra
    (parcial o pagada).
    """
    def escribir():
        pago = servicio.registrar_pago_proveedor(
            db, proveedor_id, dueno.id_usuario, payload.compra_id, payload.monto, payload.nota,
        )
        return {"id_pago_proveedor": pago.id_pago_proveedor, "id_compra": pago.id_compra,
                "monto": pago.monto, "nota": pago.nota}
    return ejecutar(db, dueno, f"pago_proveedor:{proveedor_id}", clave, payload.model_dump(mode="json"), escribir)
