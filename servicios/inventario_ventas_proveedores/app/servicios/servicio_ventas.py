# Responsable: Miguelangel. Logica de negocio: ventas de contado y su detalle.
from sqlalchemy.orm import Session
from app.modelos import Venta, DetalleVenta, Producto
from app.servicios.excepciones import NoEncontradoError, ReglaNegocioError


def registrar_venta_contado(db: Session, usuario_id: int, items: list[dict],
                             observacion: str | None = None) -> Venta:
    if not items:
        raise ReglaNegocioError("La venta necesita al menos un producto")

    productos = {}
    for item in items:
        producto = db.get(Producto, item["producto_id"])
        if producto is None or not producto.activo:
            raise NoEncontradoError(f"Producto {item['producto_id']} no encontrado")
        if producto.existencia < item["cantidad"]:
            raise ReglaNegocioError(
                f"Stock insuficiente para '{producto.nombre}': "
                f"hay {producto.existencia}, se pidieron {item['cantidad']}"
            )
        productos[item["producto_id"]] = producto

    venta = Venta(tipo="contado", id_cliente=None, id_usuario=usuario_id, total=0, nota=observacion)
    db.add(venta)
    db.flush()  # asigna id_venta antes de insertar el detalle

    total = 0
    for item in items:
        producto = productos[item["producto_id"]]
        precio_unitario = item.get("precio_unitario") or float(producto.precio_venta)
        subtotal = round(precio_unitario * item["cantidad"], 2)
        total += subtotal
        db.add(DetalleVenta(
            id_venta=venta.id_venta,
            id_producto=producto.id_producto,
            cantidad=item["cantidad"],
            precio_unitario=precio_unitario,
            subtotal=subtotal,
        ))
        producto.existencia -= item["cantidad"]

    venta.total = total
    db.commit()
    db.refresh(venta)
    return venta


def listar_ventas(db: Session) -> list[Venta]:
    return db.query(Venta).filter(Venta.tipo == "contado").order_by(Venta.fecha.desc()).all()


def obtener_venta(db: Session, venta_id: int) -> Venta:
    venta = db.get(Venta, venta_id)
    if venta is None or venta.tipo != "contado":
        raise NoEncontradoError("Venta no encontrada")
    return venta
