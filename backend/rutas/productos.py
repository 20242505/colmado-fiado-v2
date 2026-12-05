# Responsable: Miguelangel. Endpoints de productos/categorías e inventario (stock).
# Los errores de negocio (NoEncontradoError, ReglaNegocioError) los convierte main.py en {codigo, mensaje}.
import hashlib
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.modelos import CodigoBarras, HistorialEtiqueta, MovimientoInventario, PresentacionProducto, UnidadMedida
from backend.servicios.catalogo import (CantidadPositiva, CantidadPositivaOAcotada, DatosLinea, Modalidad,
                                        SeparadoresCodigo, buscar_codigo, normalizar_codigo, precio_presentacion,
                                        preparar_venta, presentacion)
from backend.servicios.idempotencia import ClaveOperacion, ejecutar
from backend.servicios.etiquetas import etiqueta
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError

from backend.auth import UsuarioActual, dueno_actual, inventario_actual, usuario_actual
from backend.datos import get_db
from backend.servicios import servicio_productos as servicio
from backend.servicios import servicio_reposicion
from backend.servicios import importacion_catalogo

router = APIRouter(prefix="/productos", tags=["Productos y Categorías"])


# --- Esquemas de productos y categorías ---
class CategoriaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=60)


class ProductoCreate(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=30)
    categoria_id: int
    nombre: str = Field(..., min_length=1, max_length=100)
    precio_venta: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    precio_compra: CantidadPositivaOAcotada
    stock: CantidadPositivaOAcotada = Decimal(0)
    stock_minimo: CantidadPositivaOAcotada = Decimal(0)
    stock_maximo: CantidadPositivaOAcotada | None = None
    modalidad: Modalidad = "unidad"
    unidad_base: str = Field(default="unidad", max_length=12)
    unidad_venta: str = Field(default="unidad", max_length=12)
    descripcion: str | None = Field(default=None, max_length=250)
    subcategoria: str | None = Field(default=None, max_length=70)


class ProductoUpdate(BaseModel):
    codigo: str | None = Field(default=None, min_length=1, max_length=30)
    categoria_id: int | None = None
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    precio_venta: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    precio_compra: CantidadPositivaOAcotada | None = None
    stock_minimo: CantidadPositivaOAcotada | None = None
    stock: CantidadPositivaOAcotada | None = None
    stock_maximo: CantidadPositivaOAcotada | None = None
    stock_anterior: CantidadPositivaOAcotada | None = None
    modalidad: Modalidad | None = None
    unidad_base: str | None = Field(default=None, max_length=12)
    unidad_venta: str | None = Field(default=None, max_length=12)
    descripcion: str | None = Field(default=None, max_length=250)
    subcategoria: str | None = Field(default=None, max_length=70)


class AjusteStockRequest(BaseModel):
    cantidad: CantidadPositiva
    tipo: Literal["ENTRADA", "SALIDA"]
    motivo: str = Field(..., min_length=2, max_length=200)


def _producto_a_dict(p, ver_costos=True):
    datos = {
        "id_producto": p.id_producto,
        "codigo": p.codigo,
        "nombre": p.nombre,
        "id_categoria": p.id_categoria,
        "precio_venta": p.precio_venta,
        "precio_venta_exacto": str(p.precio_venta),
        "existencia_exacta": str(p.existencia),
        "modalidad": p.modalidad,
        "unidad_base": p.unidad_base,
        "unidad_venta": p.unidad_venta,
        "existencia_maxima": p.existencia_maxima,
        "descripcion": p.descripcion,
        "subcategoria": p.subcategoria,
        "existencia": p.existencia,
        "existencia_minima": p.existencia_minima,
        "activo": p.activo,
    }
    if ver_costos:
        datos["precio_compra"] = p.precio_compra
        datos["precio_compra_exacto"] = str(p.precio_compra)
        datos["costo_promedio"] = str(p.costo_promedio)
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


# Los nombres del formulario se conservan para los clientes anteriores.
def campos_producto(datos, omitir_nulos=False):
    equivalencias = {"stock": "existencia", "stock_minimo": "existencia_minima",
                     "stock_maximo": "existencia_maxima", "categoria_id": "id_categoria"}
    return {equivalencias.get(campo, campo): valor for campo, valor in datos.items()
            if not omitir_nulos or valor is not None or campo in {"stock_maximo", "descripcion", "subcategoria"}}


class DatosPresentacion(BaseModel):
    nombre: str = Field(min_length=1, max_length=30, pattern=r"^.+$")
    cantidad_base: CantidadPositiva
    precio_venta: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class DatosCodigo(BaseModel):
    codigo: str = Field(min_length=1, max_length=80)
    formato: SeparadoresCodigo
    presentacion_id: int | None = Field(default=None, gt=0)


class SolicitudEtiqueta(BaseModel):
    codigo: str = Field(min_length=1, max_length=80)
    formato: Literal["png", "svg", "pdf"]
    copias: int = Field(default=1, ge=1, le=50)
    mostrar_precio: bool = True


def formato_presentacion(fila):
    return {"id": fila.id_presentacion, "nombre": fila.nombre, "cantidad_base": str(fila.cantidad_base),
            "precio_venta": str(fila.precio_venta) if fila.precio_venta is not None else None}


def formatos(db, producto):
    return db.scalars(select(PresentacionProducto).where(
        PresentacionProducto.negocio_id == producto.negocio_id,
        PresentacionProducto.id_producto == producto.id_producto,
    ).order_by(PresentacionProducto.nombre)).all()


@router.get("/unidades")
def unidades(db: Session = Depends(get_db)):
    return {"data": [{"codigo": u.codigo, "nombre": u.nombre, "dimension": u.dimension, "factor": str(u.factor)}
                     for u in db.scalars(select(UnidadMedida).order_by(UnidadMedida.dimension, UnidadMedida.nombre))]}


@router.get("/buscar-codigo")
def resolver_codigo(codigo: str = Query(min_length=1, max_length=80), db: Session = Depends(get_db),
                    actor: UsuarioActual = Depends(usuario_actual)):
    producto, registro = buscar_codigo(db, actor.negocio_id, codigo.strip())
    return {"producto": _producto_a_dict(producto, actor.rol != "empleado"),
            "codigo": registro.codigo if registro else producto.codigo,
            "presentacion_id": registro.id_presentacion if registro else None}


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_producto(payload: ProductoCreate, db: Session = Depends(get_db),
                   actor: UsuarioActual = Depends(inventario_actual), clave: ClaveOperacion = None):
    return ejecutar(db, actor, "crear_producto", clave, payload.model_dump(mode="json"),
                    lambda: _producto_a_dict(servicio.crear_producto(db, actor, **campos_producto(payload.model_dump()))))


@router.get("")
def listar_productos(categoria_id: int | None = Query(default=None), db: Session = Depends(get_db),
                     usuario: UsuarioActual = Depends(usuario_actual)):
    productos = servicio.listar_productos(db, usuario.negocio_id, categoria_id)
    return {"data": [_producto_a_dict(p, usuario.rol != "empleado") for p in productos]}


@router.get("/reposicion/pendientes")
def listar_productos_a_reponer(db: Session = Depends(get_db),
                              actor: UsuarioActual = Depends(inventario_actual)):
    return {"data": servicio_reposicion.productos_a_reponer(db, actor.negocio_id)}


@router.get("/importacion/plantilla", dependencies=[Depends(inventario_actual)])
def plantilla_importacion():
    return Response(importacion_catalogo.plantilla(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="plantilla-catalogo.csv"',
    })


async def leer_importacion(peticion, formato):
    archivo = bytearray()
    async for trozo in peticion.stream():
        if len(archivo) + len(trozo) > importacion_catalogo.LIMITE_ARCHIVO:
            raise ErrorNegocio("El archivo supera los 2 MB permitidos.", "ARCHIVO_INVALIDO", 413)
        archivo.extend(trozo)
    huella = hashlib.sha256(archivo).hexdigest()
    return huella, await run_in_threadpool(importacion_catalogo.leer_archivo, archivo, formato)


@router.post("/importacion/vista-previa")
async def vista_previa_importacion(peticion: Request, formato: Literal["csv", "xlsx"],
                                  db: Session = Depends(get_db), actor: UsuarioActual = Depends(inventario_actual)):
    huella, datos = await leer_importacion(peticion, formato)
    filas = await run_in_threadpool(importacion_catalogo.validar, db, actor, datos, ProductoCreate)
    return {"huella": huella, "validas": sum(not errores for _, _, _, errores in filas), "filas": [
        {"fila": numero, "codigo": valores.get("codigo", ""), "nombre": valores.get("nombre", ""), "errores": errores}
        for numero, valores, _, errores in filas
    ]}


@router.post("/importacion/confirmar", status_code=201)
async def aplicar_importacion(peticion: Request, formato: Literal["csv", "xlsx"],
                              huella: str = Query(pattern=r"^[0-9a-f]{64}$"), db: Session = Depends(get_db),
                              actor: UsuarioActual = Depends(inventario_actual), clave: ClaveOperacion = None):
    if not clave:
        raise ErrorNegocio("Indica una clave para identificar esta importación.", "IDEMPOTENCIA_REQUERIDA")
    huella_archivo, datos = await leer_importacion(peticion, formato)
    if huella != huella_archivo:
        raise ErrorNegocio("El archivo cambió. Genera una vista previa nueva.", "ARCHIVO_CAMBIO", 409)

    def escribir():
        db.execute(select(func.pg_advisory_xact_lock(65002, actor.negocio_id)))
        filas = importacion_catalogo.validar(db, actor, datos, ProductoCreate)
        if any(errores for _, _, _, errores in filas):
            raise ErrorNegocio("El catálogo contiene errores. Actualiza la vista previa.", "IMPORTACION_INVALIDA", 409)
        altas = servicio.crear_productos(db, actor, [campos_producto(p.model_dump()) for _, _, p, _ in filas])
        return {"importados": len(altas)}

    return await run_in_threadpool(ejecutar, db, actor, "importar_catalogo", clave, {"huella": huella, "formato": formato}, escribir)


@router.get("/{producto_id}")
def obtener_producto(producto_id: int, db: Session = Depends(get_db),
                     usuario: UsuarioActual = Depends(usuario_actual)):
    return _producto_a_dict(servicio.obtener_producto(db, producto_id, usuario.negocio_id), usuario.rol != "empleado")


@router.put("/{producto_id}")
def actualizar_producto(producto_id: int, payload: ProductoUpdate, db: Session = Depends(get_db),
                        actor: UsuarioActual = Depends(inventario_actual), clave: ClaveOperacion = None):
    return ejecutar(db, actor, f"editar_producto:{producto_id}", clave, payload.model_dump(mode="json", exclude_unset=True),
                    lambda: _producto_a_dict(servicio.actualizar_producto(
                        db, producto_id, actor, **campos_producto(payload.model_dump(exclude_unset=True), True),
                    )))


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db), actor: UsuarioActual = Depends(dueno_actual)):
    servicio.eliminar_producto(db, producto_id, actor.negocio_id)


@router.get("/{producto_id}/stock")
def consultar_stock(producto_id: int, db: Session = Depends(get_db), actor: UsuarioActual = Depends(usuario_actual)):
    return {"producto_id": producto_id, "stock_actual": servicio.obtener_producto(db, producto_id, actor.negocio_id).existencia}


@router.post("/{producto_id}/cotizar")
def cotizar(producto_id: int, datos: DatosLinea, db: Session = Depends(get_db),
            actor: UsuarioActual = Depends(usuario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id)
    calculo = preparar_venta(db, producto, datos)
    if calculo.base > producto.existencia:
        raise ErrorNegocio("La cantidad supera las existencias disponibles.", "SIN_EXISTENCIA", 409)
    return {"cantidad_base": str(calculo.base), "cantidad": str(calculo.comercial), "unidad": calculo.unidad,
            "precio_unitario": str(calculo.precio), "subtotal": str(calculo.subtotal),
            "existencia": str(producto.existencia)}


@router.post("/{producto_id}/stock/ajustar")
def ajustar_stock(producto_id: int, payload: AjusteStockRequest, db: Session = Depends(get_db),
                  actor: UsuarioActual = Depends(inventario_actual), clave: ClaveOperacion = None):
    def escribir():
        producto = servicio.ajustar_stock(db, producto_id, actor, payload.cantidad, payload.tipo, payload.motivo)
        return {"mensaje": "Stock ajustado", "producto_id": producto_id, "stock_actual": producto.existencia}
    return ejecutar(db, actor, f"ajustar_stock:{producto_id}", clave, payload.model_dump(mode="json"), escribir)


@router.get("/{producto_id}/presentaciones")
def listar_presentaciones(producto_id: int, db: Session = Depends(get_db), actor: UsuarioActual = Depends(usuario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id)
    return {"data": [formato_presentacion(fila) for fila in formatos(db, producto)]}


@router.post("/{producto_id}/presentaciones", status_code=201)
def crear_presentacion(producto_id: int, payload: DatosPresentacion, db: Session = Depends(get_db),
                       actor: UsuarioActual = Depends(inventario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id, bloquear=True)
    fila = PresentacionProducto(negocio_id=actor.negocio_id, id_producto=producto.id_producto, **payload.model_dump())
    db.add(fila)
    db.commit()
    return formato_presentacion(fila)


def serializar_codigo(fila):
    return {"codigo": fila.codigo, "formato": fila.formato, "interno": fila.es_interno,
            "presentacion_id": fila.id_presentacion}


@router.get("/{producto_id}/codigos")
def listar_codigos(producto_id: int, db: Session = Depends(get_db), actor: UsuarioActual = Depends(inventario_actual)):
    servicio.obtener_producto(db, producto_id, actor.negocio_id)
    filas = db.scalars(select(CodigoBarras).where(
        CodigoBarras.negocio_id == actor.negocio_id, CodigoBarras.id_producto == producto_id,
    ).order_by(CodigoBarras.es_interno.desc(), CodigoBarras.codigo)).all()
    return {"data": [serializar_codigo(fila) for fila in filas]}


@router.post("/{producto_id}/codigos", status_code=201)
def asociar_codigo(producto_id: int, payload: DatosCodigo, db: Session = Depends(get_db),
                   actor: UsuarioActual = Depends(inventario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id)
    if payload.presentacion_id is not None:
        presentacion(db, producto, payload.presentacion_id)
    fila = CodigoBarras(negocio_id=actor.negocio_id, id_producto=producto_id,
                       codigo=normalizar_codigo(payload.codigo, payload.formato), formato=payload.formato,
                       id_presentacion=payload.presentacion_id)
    db.add(fila)
    db.commit()
    return serializar_codigo(fila)


@router.post("/{producto_id}/etiquetas")
def generar_etiqueta(producto_id: int, datos: SolicitudEtiqueta, db: Session = Depends(get_db),
                     actor: UsuarioActual = Depends(inventario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id)
    codigo = db.get(CodigoBarras, (actor.negocio_id, datos.codigo))
    if codigo is None or codigo.id_producto != producto_id:
        raise NoEncontradoError("El código no pertenece al producto.")
    if datos.copias > 1 and datos.formato != "pdf":
        raise ErrorNegocio("Selecciona PDF para generar varias copias.")
    precio = producto.precio_venta
    titulo = producto.nombre
    if codigo.id_presentacion is not None:
        paquete = presentacion(db, producto, codigo.id_presentacion)
        titulo += " · " + paquete.nombre
        precio = precio_presentacion(db, producto, paquete)
    contenido, mime = etiqueta(codigo.codigo, codigo.formato, titulo, precio if datos.mostrar_precio else None,
                               datos.formato, datos.copias)
    db.add(HistorialEtiqueta(negocio_id=actor.negocio_id, codigo=codigo.codigo,
                            usuario_id=actor.id_usuario, formato=datos.formato, copias=datos.copias))
    db.commit()
    return Response(contenido, media_type=mime, headers={
        "Content-Disposition": f'attachment; filename="etiqueta-{producto_id}.{datos.formato}"',
    })


@router.get("/{producto_id}/kardex")
def kardex(producto_id: int, db: Session = Depends(get_db), actor: UsuarioActual = Depends(inventario_actual)):
    producto = servicio.obtener_producto(db, producto_id, actor.negocio_id)
    filas = db.scalars(select(MovimientoInventario).where(
        MovimientoInventario.negocio_id == actor.negocio_id, MovimientoInventario.id_producto == producto_id,
    ).order_by(MovimientoInventario.id_movimiento.desc()).limit(200))
    return {"unidad": producto.unidad_base, "data": [
        {"id": f.id_movimiento, "fecha": f.fecha, "tipo": f.tipo, "cantidad": str(f.cantidad),
         "anterior": str(f.anterior), "posterior": str(f.posterior), "costo_unitario": str(f.costo_unitario),
         "referencia_id": f.referencia_id, "usuario_id": f.usuario_id, "motivo": f.motivo}
        for f in filas
    ]}
