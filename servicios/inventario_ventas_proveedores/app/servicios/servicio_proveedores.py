# Responsable: Miguelangel. Logica de negocio: proveedores, compras y pagos a proveedor.
from datetime import date
from decimal import Decimal
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.modelos import Proveedor, Compra, DetalleCompra, PagoProveedor, Producto
from app.servicios.excepciones import NoEncontradoError, ReglaNegocioError
from app.servicios.servicio_productos import sumar_existencia

CENTAVO = Decimal("0.01")


def crear_proveedor(db: Session, nombre: str, contacto: str | None, telefono: str | None) -> Proveedor:
    proveedor = Proveedor(nombre=nombre, contacto=contacto, telefono=telefono)
    db.add(proveedor)
    db.commit()
    db.refresh(proveedor)
    return proveedor


def listar_proveedores(db: Session) -> list[Proveedor]:
    return db.query(Proveedor).filter(Proveedor.activo == True).order_by(Proveedor.nombre).all()


def obtener_proveedor(db: Session, proveedor_id: int) -> Proveedor:
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None or not proveedor.activo:
        raise NoEncontradoError("Proveedor no encontrado")
    return proveedor


def actualizar_proveedor(db: Session, proveedor_id: int, **cambios) -> Proveedor:
    proveedor = obtener_proveedor(db, proveedor_id)
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(proveedor, campo, valor)
    db.commit()
    db.refresh(proveedor)
    return proveedor


def eliminar_proveedor(db: Session, proveedor_id: int) -> None:
    proveedor = obtener_proveedor(db, proveedor_id)
    proveedor.activo = False
    db.commit()


def registrar_compra(db: Session, proveedor_id: int, usuario_id: int, items: list[dict],
                      fecha_vencimiento: date | None = None) -> Compra:
    obtener_proveedor(db, proveedor_id)
    if not items:
        raise ReglaNegocioError("La compra necesita al menos un producto")

    # Si el mismo producto viene en varias líneas con el mismo costo, se suman.
    pedido: dict[tuple[int, Decimal], int] = {}
    for item in items:
        clave = (item["producto_id"], item["costo_unitario"])
        pedido[clave] = pedido.get(clave, 0) + item["cantidad"]

    productos = {}
    for producto_id, _ in pedido:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise NoEncontradoError(f"Producto {producto_id} no encontrado")
        productos[producto_id] = producto

    compra = Compra(id_proveedor=proveedor_id, id_usuario=usuario_id, total=0,
                     fecha_vencimiento=fecha_vencimiento)
    db.add(compra)
    db.flush()  # asigna id_compra antes de insertar el detalle

    total = Decimal("0")
    for (producto_id, costo_unitario), cantidad in pedido.items():
        subtotal = (costo_unitario * cantidad).quantize(CENTAVO)
        total += subtotal
        db.add(DetalleCompra(
            id_compra=compra.id_compra,
            id_producto=producto_id,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            subtotal=subtotal,
        ))
        sumar_existencia(db, producto_id, cantidad)

    compra.total = total
    db.commit()
    db.refresh(compra)
    return compra


def listar_compras_proveedor(db: Session, proveedor_id: int) -> list[Compra]:
    obtener_proveedor(db, proveedor_id)
    return db.query(Compra).filter(Compra.id_proveedor == proveedor_id).order_by(Compra.fecha.desc()).all()


def registrar_pago_proveedor(db: Session, proveedor_id: int, usuario_id: int, compra_id: int,
                              monto: Decimal, nota: str | None = None) -> PagoProveedor:
    obtener_proveedor(db, proveedor_id)
    # Bloquea la compra hasta el commit: dos pagos simultáneos no pueden pasar de lo que se debe.
    compra = (db.query(Compra)
                .with_hint(Compra, "WITH (UPDLOCK, ROWLOCK)", "mssql")
                .filter(Compra.id_compra == compra_id)
                .populate_existing()
                .one_or_none())
    if compra is None or compra.id_proveedor != proveedor_id:
        raise NoEncontradoError("Compra no encontrada para este proveedor")

    # Decimal, no float: 0.10 + 0.20 da exactamente 0.30 y el pago exacto cierra la compra.
    pagado = db.query(func.coalesce(func.sum(PagoProveedor.monto), 0)).filter(
        PagoProveedor.id_compra == compra_id).scalar()
    pendiente = compra.total - Decimal(pagado)
    if pendiente <= 0:
        raise ReglaNegocioError("Esta compra ya está pagada", codigo="PAGO_INVALIDO", estado=409)
    if monto > pendiente:
        raise ReglaNegocioError(
            f"El pago ({monto}) es mayor que lo pendiente de la compra ({pendiente})",
            codigo="PAGO_INVALIDO",
        )

    pago = PagoProveedor(id_compra=compra_id, id_usuario=usuario_id, monto=monto, nota=nota)
    db.add(pago)
    compra.estado_pago = "pagada" if monto == pendiente else "parcial"
    db.commit()
    db.refresh(pago)
    return pago
