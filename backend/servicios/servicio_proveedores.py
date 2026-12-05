# Responsable: Miguelangel. Logica de negocio: proveedores, compras y pagos a proveedor.
from datetime import date
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from backend.modelos import Proveedor, Compra, DetalleCompra, PagoProveedor, Producto
from backend.servicios.excepciones import NoEncontradoError, ReglaNegocioError
from backend.servicios.catalogo import convertir, presentacion
from backend.servicios import precision
from backend.servicios.servicio_productos import mover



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


def registrar_compra(db: Session, proveedor_id: int, actor, items,
                      fecha_vencimiento: date | None = None) -> Compra:
    obtener_proveedor(db, proveedor_id)
    ids = {linea.producto_id for linea in items}
    productos = {p.id_producto: p for p in db.scalars(select(Producto).where(
        Producto.id_producto.in_(ids), Producto.negocio_id == actor.negocio_id, Producto.activo,
    ).order_by(Producto.id_producto).with_for_update())}
    compra = Compra(id_proveedor=proveedor_id, id_usuario=actor.id_usuario, total=0,
                    fecha_vencimiento=fecha_vencimiento)
    db.add(compra)
    db.flush()
    total = Decimal(0)
    for linea in items:
        producto = productos.get(linea.producto_id)
        if producto is None:
            raise NoEncontradoError(f"Producto {linea.producto_id} no encontrado.")
        if (producto.modalidad == "unidad" or linea.presentacion_id) and linea.cantidad != linea.cantidad.to_integral_value():
            raise ReglaNegocioError("La cantidad de unidades o paquetes debe ser entera.")
        unidad = linea.unidad or producto.unidad_base
        if linea.presentacion_id:
            paquete = presentacion(db, producto, linea.presentacion_id)
            base = precision.cantidad(linea.cantidad * paquete.cantidad_base)
            unidad = paquete.nombre
        else:
            base = precision.cantidad(convertir(db, linea.cantidad, unidad, producto.unidad_base))
        if base <= 0:
            raise ReglaNegocioError("La cantidad recibida está por debajo de la precisión admitida.")
        importe = linea.costo_unitario * linea.cantidad
        subtotal = precision.dinero(importe)
        costo_base = precision.costo(importe / base)
        total += subtotal
        db.add(DetalleCompra(
            id_compra=compra.id_compra, id_producto=producto.id_producto, cantidad=base,
            cantidad_comercial=linea.cantidad, unidad_comercial=unidad, costo_unitario=costo_base,
            subtotal=subtotal,
        ))
        mover(db, producto, base, actor.id_usuario, "compra", compra.id_compra, costo_entrada=costo_base)
    compra.total = total
    return compra


def listar_compras_proveedor(db: Session, proveedor_id: int) -> list[Compra]:
    obtener_proveedor(db, proveedor_id)
    return db.query(Compra).filter(Compra.id_proveedor == proveedor_id).order_by(Compra.fecha.desc()).all()


def registrar_pago_proveedor(db: Session, proveedor_id: int, usuario_id: int, compra_id: int,
                              monto: Decimal, nota: str | None = None) -> PagoProveedor:
    obtener_proveedor(db, proveedor_id)
    # Bloquea la compra hasta el commit: dos pagos simultáneos no pueden pasar de lo que se debe.
    compra = (db.query(Compra)
                .with_for_update()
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
    db.flush()
    return pago
