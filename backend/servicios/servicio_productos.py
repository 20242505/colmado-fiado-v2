# Responsable: Miguelangel. Logica de negocio: categorias, productos y stock.
from decimal import Decimal
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from backend.modelos import Categoria, Producto
from backend.servicios.excepciones import NoEncontradoError, ReglaNegocioError


def crear_categoria(db: Session, nombre: str) -> Categoria:
    categoria = Categoria(nombre=nombre)
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


def listar_categorias(db: Session) -> list[Categoria]:
    return db.query(Categoria).order_by(Categoria.nombre).all()


def actualizar_categoria(db: Session, categoria_id: int, nombre: str) -> Categoria:
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise NoEncontradoError("Categoria no encontrada")
    categoria.nombre = nombre
    db.commit()
    db.refresh(categoria)
    return categoria


def eliminar_categoria(db: Session, categoria_id: int) -> None:
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise NoEncontradoError("Categoria no encontrada")
    db.delete(categoria)
    db.commit()


def crear_producto(db: Session, codigo: str, nombre: str, id_categoria: int,
                    precio_compra: Decimal, precio_venta: Decimal,
                    existencia: int = 0, existencia_minima: int = 0) -> Producto:
    if db.get(Categoria, id_categoria) is None:
        raise ReglaNegocioError("La categoria indicada no existe")
    producto = Producto(
        codigo=codigo, nombre=nombre, id_categoria=id_categoria,
        precio_compra=precio_compra, precio_venta=precio_venta,
        existencia=existencia, existencia_minima=existencia_minima,
    )
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto


def listar_productos(db: Session, id_categoria: int | None = None) -> list[Producto]:
    consulta = db.query(Producto).filter(Producto.activo == True)
    if id_categoria is not None:
        consulta = consulta.filter(Producto.id_categoria == id_categoria)
    return consulta.order_by(Producto.nombre).all()


def obtener_producto(db: Session, producto_id: int) -> Producto:
    producto = db.get(Producto, producto_id)
    if producto is None or not producto.activo:
        raise NoEncontradoError("Producto no encontrado")
    return producto


def actualizar_producto(db: Session, producto_id: int, stock_anterior: int | None = None, **cambios) -> Producto:
    producto = db.scalar(select(Producto).where(
        Producto.id_producto == producto_id, Producto.activo,
    ).with_for_update())
    if producto is None:
        raise NoEncontradoError("Producto no encontrado")
    if cambios.get("existencia") is not None and producto.existencia != stock_anterior:
        raise ReglaNegocioError(
            "La existencia cambió mientras editabas. Actualiza el inventario antes de volver a guardar.",
            "STOCK_CAMBIO", 409,
        )
    if cambios.get("id_categoria") is not None and db.get(Categoria, cambios["id_categoria"]) is None:
        raise ReglaNegocioError("La categoria indicada no existe")
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto


def eliminar_producto(db: Session, producto_id: int) -> None:
    producto = obtener_producto(db, producto_id)
    producto.activo = False
    db.commit()


def consultar_stock(db: Session, producto_id: int) -> int:
    return obtener_producto(db, producto_id).existencia


# La existencia se cambia con un solo UPDATE que revisa y suma/resta a la vez
# (existencia = existencia - n WHERE existencia >= n). Si se leyera, restara en Python
# y se guardara, dos ventas simultáneas pisarían el valor de la otra.
def descontar_existencia(db: Session, producto: Producto, cantidad: int) -> None:
    filas = db.execute(
        update(Producto)
        .where(Producto.id_producto == producto.id_producto, Producto.activo, Producto.existencia >= cantidad)
        .values(existencia=Producto.existencia - cantidad)
    ).rowcount
    if filas == 0:
        raise ReglaNegocioError(
            f"Ya no hay suficiente '{producto.nombre}': otra operación se llevó la existencia",
            codigo="SIN_EXISTENCIA", estado=409,
        )


def sumar_existencia(db: Session, producto_id: int, cantidad: int) -> None:
    db.execute(
        update(Producto)
        .where(Producto.id_producto == producto_id)
        .values(existencia=Producto.existencia + cantidad)
    )


def ajustar_stock(db: Session, producto_id: int, cantidad: int, tipo: str, motivo: str) -> Producto:
    producto = obtener_producto(db, producto_id)
    if tipo == "SALIDA":
        if producto.existencia < cantidad:
            raise ReglaNegocioError(
                f"Stock insuficiente: hay {producto.existencia}, se pidieron {cantidad}",
                codigo="SIN_EXISTENCIA", estado=409,
            )
        descontar_existencia(db, producto, cantidad)
    else:
        sumar_existencia(db, producto_id, cantidad)
    db.commit()
    db.refresh(producto)
    return producto
