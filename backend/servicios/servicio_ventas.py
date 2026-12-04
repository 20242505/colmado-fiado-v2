# Responsable: Miguelangel. Logica de negocio: ventas de contado y su detalle.
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.modelos import Venta, DetalleVenta, Producto
from backend.servicios.excepciones import NoEncontradoError, ReglaNegocioError
from backend.servicios.servicio_productos import descontar_existencia

CENTAVO = Decimal("0.01")


def agrupar_lineas(items: list[dict]) -> dict[int, int]:
    """Suma las cantidades si el mismo producto viene en varias líneas."""
    pedido: dict[int, int] = {}
    for item in items:
        pedido[item["producto_id"]] = pedido.get(item["producto_id"], 0) + item["cantidad"]
    return pedido


def registrar_venta_contado(db: Session, usuario_id: int, items: list[dict],
                             observacion: str | None = None) -> Venta:
    if not items:
        raise ReglaNegocioError("La venta necesita al menos un producto")

    pedido = agrupar_lineas(items)
    productos = {}
    for producto_id, cantidad in sorted(pedido.items()):
        producto = db.get(Producto, producto_id)
        if producto is None or not producto.activo:
            raise NoEncontradoError(f"Producto {producto_id} no encontrado")
        if producto.existencia < cantidad:
            raise ReglaNegocioError(
                f"Stock insuficiente para '{producto.nombre}': "
                f"hay {producto.existencia}, se pidieron {cantidad}",
                codigo="SIN_EXISTENCIA", estado=409,
            )
        productos[producto_id] = producto

    venta = Venta(tipo="contado", id_cliente=None, id_usuario=usuario_id, total=0, nota=observacion)
    db.add(venta)
    db.flush()  # asigna id_venta antes de insertar el detalle

    total = Decimal("0")
    for producto_id, cantidad in sorted(pedido.items()):
        producto = productos[producto_id]
        # El precio siempre sale de la base: el cliente no puede decidirlo.
        precio_unitario = producto.precio_venta
        subtotal = (precio_unitario * cantidad).quantize(CENTAVO)
        total += subtotal
        db.add(DetalleVenta(
            id_venta=venta.id_venta,
            id_producto=producto_id,
            cantidad=cantidad,
            precio_unitario=precio_unitario,
            subtotal=subtotal,
        ))
        descontar_existencia(db, producto, cantidad)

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
