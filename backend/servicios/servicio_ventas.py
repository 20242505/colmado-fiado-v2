# Responsable del flujo original: Miguelangel.
from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modelos import DetalleVenta, MedicionPeso, Producto, Venta
from backend.servicios.catalogo import preparar_venta
from backend.servicios.excepciones import NoEncontradoError, ReglaNegocioError
from backend.servicios.jornada import exigir_dia_abierto
from backend.servicios.servicio_productos import mover


def preparar_detalle(db, actor, items):
    ids = {item.producto_id for item in items}
    productos = {p.id_producto: p for p in db.scalars(select(Producto).where(
        Producto.id_producto.in_(ids), Producto.negocio_id == actor.negocio_id, Producto.activo,
    ).order_by(Producto.id_producto).with_for_update())}
    lineas = []
    consumo = defaultdict(Decimal)
    for item in items:
        producto = productos.get(item.producto_id)
        if producto is None:
            raise NoEncontradoError(f"Producto {item.producto_id} no encontrado.")
        seleccion = preparar_venta(db, producto, item)
        consumo[producto.id_producto] += seleccion.base
        if consumo[producto.id_producto] > producto.existencia:
            raise ReglaNegocioError(f"Stock insuficiente para {producto.nombre}.", "SIN_EXISTENCIA", 409)
        lineas.append((producto, item, seleccion))
    return lineas


def guardar_detalle(db, venta, lineas, actor):
    for producto, item, seleccion in lineas:
        detalle = DetalleVenta(
            id_venta=venta.id_venta, id_producto=producto.id_producto, cantidad=seleccion.base,
            cantidad_comercial=seleccion.comercial, unidad_comercial=seleccion.unidad,
            codigo_escaneado=item.codigo_escaneado, precio_unitario=seleccion.precio,
            costo_unitario=producto.costo_promedio, subtotal=seleccion.subtotal,
        )
        db.add(detalle)
        if item.pesaje:
            db.flush()
            db.add(MedicionPeso(id_detalle_venta=detalle.id_detalle_venta, **item.pesaje.model_dump()))
        mover(db, producto, -seleccion.base, actor.id_usuario, "venta", venta.id_venta)


def registrar_venta_contado(db: Session, actor, items, observacion: str | None = None) -> Venta:
    fecha = exigir_dia_abierto(db)
    lineas = preparar_detalle(db, actor, items)
    total = sum((seleccion.subtotal for _, _, seleccion in lineas), Decimal(0))
    venta = Venta(tipo="contado", id_cliente=None, id_usuario=actor.id_usuario,
                  total=total, nota=observacion, fecha=fecha)
    db.add(venta)
    db.flush()
    guardar_detalle(db, venta, lineas, actor)
    return venta


def listar_ventas(db: Session, vendedor: int | None = None) -> list[Venta]:
    consulta = db.query(Venta).filter(Venta.tipo == "contado")
    if vendedor is not None:
        consulta = consulta.filter(Venta.id_usuario == vendedor)
    return consulta.order_by(Venta.fecha.desc()).all()


def obtener_venta(db: Session, venta_id: int, vendedor: int | None = None) -> Venta:
    venta = db.get(Venta, venta_id)
    if venta is None or venta.tipo != "contado" or (vendedor is not None and venta.id_usuario != vendedor):
        raise NoEncontradoError("Venta no encontrada")
    return venta
