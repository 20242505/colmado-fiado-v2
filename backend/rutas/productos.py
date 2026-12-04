# Responsable: Miguelangel. Endpoints de productos/categorías e inventario (stock).
# Los errores de negocio (NoEncontradoError, ReglaNegocioError) los convierte main.py en {codigo, mensaje}.
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, dueno_actual, inventario_actual, usuario_actual
from backend.datos import get_db
from backend.servicios import servicio_productos as servicio
from backend.servicios import servicio_reposicion

router = APIRouter(prefix="/productos", tags=["Productos y Categorías"])


# --- Esquemas de productos y categorías ---
class CategoriaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=60)


class ProductoCreate(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=30)
    categoria_id: int
    nombre: str = Field(..., min_length=1, max_length=100)
    precio_venta: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    precio_compra: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0)
    stock_minimo: int = Field(default=0, ge=0)


class ProductoUpdate(BaseModel):
    codigo: str | None = Field(default=None, min_length=1, max_length=30)
    categoria_id: int | None = None
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    precio_venta: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    precio_compra: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    stock_minimo: int | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    stock_anterior: int | None = Field(default=None, ge=0)


class AjusteStockRequest(BaseModel):
    cantidad: int = Field(..., gt=0)
    tipo: Literal["ENTRADA", "SALIDA"]
    motivo: str = Field(..., min_length=2, max_length=200)


def _producto_a_dict(p, ver_costos=True):
    datos = {
        "id_producto": p.id_producto,
        "codigo": p.codigo,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "precio_venta": float(p.precio_venta),
        "existencia": p.existencia,
        "existencia_minima": p.existencia_minima,
        "activo": p.activo,
    }
    if ver_costos:
        datos["precio_compra"] = float(p.precio_compra)
    return datos


# --- Categorías ---
@router.post("/categorias", status_code=status.HTTP_201_CREATED, dependencies=[Depends(inventario_actual)])
def crear_categoria(payload: CategoriaCreate, db: Session = Depends(get_db)):
    categoria = servicio.crear_categoria(db, payload.nombre)
    return {"id_categoria": categoria.id_categoria, "nombre": categoria.nombre}


@router.get("/categorias")
def listar_categorias(db: Session = Depends(get_db)):
    categorias = servicio.listar_categorias(db)
    return {"data": [{"id_categoria": c.id_categoria, "nombre": c.nombre} for c in categorias]}


@router.put("/categorias/{categoria_id}", dependencies=[Depends(inventario_actual)])
def actualizar_categoria(categoria_id: int, payload: CategoriaCreate, db: Session = Depends(get_db)):
    categoria = servicio.actualizar_categoria(db, categoria_id, payload.nombre)
    return {"id_categoria": categoria.id_categoria, "nombre": categoria.nombre}


@router.delete("/categorias/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(dueno_actual)])
def eliminar_categoria(categoria_id: int, db: Session = Depends(get_db)):
    servicio.eliminar_categoria(db, categoria_id)
    return None


# --- Productos ---
@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(inventario_actual)])
def crear_producto(payload: ProductoCreate, db: Session = Depends(get_db)):
    producto = servicio.crear_producto(
        db, codigo=payload.codigo, nombre=payload.nombre, id_categoria=payload.categoria_id,
        precio_compra=payload.precio_compra, precio_venta=payload.precio_venta,
        existencia=payload.stock, existencia_minima=payload.stock_minimo,
    )
    return _producto_a_dict(producto)


@router.get("")
def listar_productos(categoria_id: int | None = Query(default=None), db: Session = Depends(get_db),
                     usuario: UsuarioActual = Depends(usuario_actual)):
    productos = servicio.listar_productos(db, categoria_id)
    return {"data": [_producto_a_dict(p, usuario.rol != "empleado") for p in productos]}


@router.get("/{producto_id}")
def obtener_producto(producto_id: int, db: Session = Depends(get_db),
                     usuario: UsuarioActual = Depends(usuario_actual)):
    return _producto_a_dict(servicio.obtener_producto(db, producto_id), usuario.rol != "empleado")


@router.put("/{producto_id}", dependencies=[Depends(inventario_actual)])
def actualizar_producto(producto_id: int, payload: ProductoUpdate, db: Session = Depends(get_db)):
    producto = servicio.actualizar_producto(
        db, producto_id,
        codigo=payload.codigo,
        id_categoria=payload.categoria_id,
        nombre=payload.nombre,
        precio_venta=payload.precio_venta,
        precio_compra=payload.precio_compra,
        existencia_minima=payload.stock_minimo,
        existencia=payload.stock,
        stock_anterior=payload.stock_anterior,
    )
    return _producto_a_dict(producto)


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(dueno_actual)])
def eliminar_producto(producto_id: int, db: Session = Depends(get_db)):
    servicio.eliminar_producto(db, producto_id)
    return None


# --- Consulta y ajuste de stock ---
@router.get("/{producto_id}/stock")
def consultar_stock(producto_id: int, db: Session = Depends(get_db)):
    return {"producto_id": producto_id, "stock_actual": servicio.consultar_stock(db, producto_id)}


@router.post("/{producto_id}/stock/ajustar", dependencies=[Depends(inventario_actual)])
def ajustar_stock(producto_id: int, payload: AjusteStockRequest, db: Session = Depends(get_db)):
    producto = servicio.ajustar_stock(db, producto_id, payload.cantidad, payload.tipo, payload.motivo)
    return {"mensaje": "Stock ajustado", "producto_id": producto_id, "stock_actual": producto.existencia}


# --- Reposición inteligente ---
@router.get("/reposicion/pendientes", dependencies=[Depends(inventario_actual)])
def listar_productos_a_reponer(db: Session = Depends(get_db)):
    return {"data": servicio_reposicion.productos_a_reponer(db)}
