# Responsable: Miguelangel. Endpoints de productos/categorías e inventario (stock).
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.datos import obtener_db
from app.servicios import excepciones as ex
from app.servicios import servicio_productos as servicio
from app.servicios import servicio_reposicion

router = APIRouter(prefix="/productos", tags=["Productos y Categorías"])


# --- Esquemas (coinciden con db/schema.sql) ---
class CategoriaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=60)


class ProductoCreate(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=30)
    categoria_id: int
    nombre: str = Field(..., min_length=1, max_length=100)
    precio_venta: float = Field(..., gt=0)
    precio_compra: float = Field(..., ge=0)
    stock: int = Field(default=0, ge=0)
    stock_minimo: int = Field(default=0, ge=0)


class ProductoUpdate(BaseModel):
    categoria_id: int | None = None
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    precio_venta: float | None = Field(default=None, gt=0)
    precio_compra: float | None = Field(default=None, ge=0)
    stock_minimo: int | None = Field(default=None, ge=0)


class AjusteStockRequest(BaseModel):
    cantidad: int = Field(..., gt=0)
    tipo: Literal["ENTRADA", "SALIDA"]
    motivo: str = Field(..., min_length=2, max_length=200)


def _producto_a_dict(p):
    return {
        "id_producto": p.id_producto,
        "codigo": p.codigo,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "precio_compra": float(p.precio_compra),
        "precio_venta": float(p.precio_venta),
        "existencia": p.existencia,
        "existencia_minima": p.existencia_minima,
        "activo": p.activo,
    }


# --- Categorías ---
@router.post("/categorias", status_code=status.HTTP_201_CREATED)
def crear_categoria(payload: CategoriaCreate, db: Session = Depends(obtener_db)):
    categoria = servicio.crear_categoria(db, payload.nombre)
    return {"id_categoria": categoria.id_categoria, "nombre": categoria.nombre}


@router.get("/categorias")
def listar_categorias(db: Session = Depends(obtener_db)):
    categorias = servicio.listar_categorias(db)
    return {"data": [{"id_categoria": c.id_categoria, "nombre": c.nombre} for c in categorias]}


@router.put("/categorias/{categoria_id}")
def actualizar_categoria(categoria_id: int, payload: CategoriaCreate, db: Session = Depends(obtener_db)):
    try:
        categoria = servicio.actualizar_categoria(db, categoria_id, payload.nombre)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"id_categoria": categoria.id_categoria, "nombre": categoria.nombre}


@router.delete("/categorias/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_categoria(categoria_id: int, db: Session = Depends(obtener_db)):
    try:
        servicio.eliminar_categoria(db, categoria_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return None


# --- Productos ---
@router.post("", status_code=status.HTTP_201_CREATED)
def crear_producto(payload: ProductoCreate, db: Session = Depends(obtener_db)):
    try:
        producto = servicio.crear_producto(
            db, codigo=payload.codigo, nombre=payload.nombre, id_categoria=payload.categoria_id,
            precio_compra=payload.precio_compra, precio_venta=payload.precio_venta,
            existencia=payload.stock, existencia_minima=payload.stock_minimo,
        )
    except ex.ReglaNegocioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _producto_a_dict(producto)


@router.get("")
def listar_productos(categoria_id: int | None = Query(default=None), db: Session = Depends(obtener_db)):
    productos = servicio.listar_productos(db, categoria_id)
    return {"data": [_producto_a_dict(p) for p in productos]}


@router.get("/{producto_id}")
def obtener_producto(producto_id: int, db: Session = Depends(obtener_db)):
    try:
        producto = servicio.obtener_producto(db, producto_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _producto_a_dict(producto)


@router.put("/{producto_id}")
def actualizar_producto(producto_id: int, payload: ProductoUpdate, db: Session = Depends(obtener_db)):
    cambios = {
        "id_categoria": payload.categoria_id,
        "nombre": payload.nombre,
        "precio_venta": payload.precio_venta,
        "precio_compra": payload.precio_compra,
        "existencia_minima": payload.stock_minimo,
    }
    try:
        producto = servicio.actualizar_producto(db, producto_id, **cambios)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _producto_a_dict(producto)


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(producto_id: int, db: Session = Depends(obtener_db)):
    try:
        servicio.eliminar_producto(db, producto_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return None


# --- Consulta y ajuste de stock ---
@router.get("/{producto_id}/stock")
def consultar_stock(producto_id: int, db: Session = Depends(obtener_db)):
    try:
        existencia = servicio.consultar_stock(db, producto_id)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"producto_id": producto_id, "stock_actual": existencia}


@router.post("/{producto_id}/stock/ajustar")
def ajustar_stock(producto_id: int, payload: AjusteStockRequest, db: Session = Depends(obtener_db)):
    try:
        producto = servicio.ajustar_stock(db, producto_id, payload.cantidad, payload.tipo, payload.motivo)
    except ex.NoEncontradoError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ex.ReglaNegocioError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "mensaje": "Stock ajustado",
        "producto_id": producto_id,
        "stock_actual": producto.existencia,
    }


# --- Reposición inteligente ---
@router.get("/reposicion/pendientes")
def listar_productos_a_reponer(db: Session = Depends(obtener_db)):
    return {"data": servicio_reposicion.productos_a_reponer(db)}
