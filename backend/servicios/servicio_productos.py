# Responsable: Miguelangel. Logica de negocio: categorias, productos y stock.
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.modelos import Categoria, MovimientoInventario, PresentacionProducto, Producto
from backend.servicios.catalogo import configurar_medidas, generar_codigo_interno
from backend.servicios.precision import costo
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


def crear_producto(db: Session, actor, **datos) -> Producto:
    if db.get(Categoria, datos["id_categoria"]) is None:
        raise ReglaNegocioError("La categoría indicada no existe.")
    configurar_medidas(db, datos["modalidad"], datos["unidad_base"], datos["unidad_venta"])
    confirmar_rango(datos["existencia_minima"], datos["existencia_maxima"])
    return crear_productos(db, actor, [datos])[0]


def crear_productos(db: Session, actor, filas) -> list[Producto]:
    productos = []
    for datos in filas:
        inicio = datos.pop("existencia")
        producto = Producto(negocio_id=actor.negocio_id, costo_promedio=datos["precio_compra"], **datos)
        db.add(producto)
        productos.append((producto, inicio))
    db.flush()
    for producto, inicio in productos:
        generar_codigo_interno(db, producto)
        if inicio:
            mover(db, producto, inicio, actor.id_usuario, "saldo_inicial", motivo="Alta de producto")
    return [producto for producto, _ in productos]


def confirmar_rango(minimo, maximo):
    if maximo is not None and maximo < minimo:
        raise ReglaNegocioError("La existencia máxima debe ser mayor o igual al mínimo.")


def listar_productos(db: Session, negocio_id: int, id_categoria: int | None = None) -> list[Producto]:
    consulta = select(Producto).where(Producto.activo, Producto.negocio_id == negocio_id)
    if id_categoria is not None:
        consulta = consulta.where(Producto.id_categoria == id_categoria)
    return db.scalars(consulta.order_by(Producto.nombre)).all()


def obtener_producto(db: Session, producto_id: int, negocio_id: int, bloquear=False) -> Producto:
    consulta = select(Producto).where(Producto.id_producto == producto_id, Producto.negocio_id == negocio_id, Producto.activo)
    producto = db.scalar(consulta.with_for_update() if bloquear else consulta)
    if producto is None:
        raise NoEncontradoError("Producto no encontrado.")
    return producto


def actualizar_producto(db: Session, producto_id: int, actor, stock_anterior=None, **cambios) -> Producto:
    producto = obtener_producto(db, producto_id, actor.negocio_id, bloquear=True)
    existencia = cambios.pop("existencia", None)
    if existencia is not None and producto.existencia != stock_anterior:
        raise ReglaNegocioError("Las existencias cambiaron al editar. Recarga el inventario.", "STOCK_CAMBIO", 409)
    if cambios.get("id_categoria") is not None and db.get(Categoria, cambios["id_categoria"]) is None:
        raise ReglaNegocioError("La categoría indicada no existe.")
    modalidad = cambios.get("modalidad") or producto.modalidad
    base = cambios.get("unidad_base") or producto.unidad_base
    venta = cambios.get("unidad_venta") or producto.unidad_venta
    if base != producto.unidad_base and (
        producto.existencia
        or db.scalar(select(MovimientoInventario.id_movimiento).where(
            MovimientoInventario.id_producto == producto_id).limit(1))
        or db.scalar(select(PresentacionProducto.id_presentacion).where(
            PresentacionProducto.id_producto == producto_id).limit(1))
    ):
        raise ReglaNegocioError("La unidad base ya se usó en existencias o presentaciones.", "UNIDAD_EN_USO", 409)
    configurar_medidas(db, modalidad, base, venta)
    minimo = cambios.get("existencia_minima", producto.existencia_minima)
    confirmar_rango(minimo, cambios.get("existencia_maxima", producto.existencia_maxima))
    for campo, valor in cambios.items():
        setattr(producto, campo, valor)
    if existencia is not None and existencia != producto.existencia:
        mover(db, producto, existencia - producto.existencia, actor.id_usuario, "ajuste", motivo="Edición de stock")
    return producto


def eliminar_producto(db: Session, producto_id: int, negocio_id: int) -> None:
    producto = obtener_producto(db, producto_id, negocio_id, bloquear=True)
    producto.activo = False
    db.commit()


def mover(db, producto, delta, usuario_id, tipo, referencia_id=None, motivo=None, costo_entrada=None):
    # Los llamadores toman el mismo bloqueo de fila antes de leer el stock.
    anterior = producto.existencia
    posterior = anterior + delta
    if posterior < 0:
        raise ReglaNegocioError(f"Stock insuficiente para {producto.nombre}.", "SIN_EXISTENCIA", 409)
    if costo_entrada is not None:
        producto.costo_promedio = costo(
            (anterior * producto.costo_promedio + delta * costo_entrada) / posterior
        )
        producto.precio_compra = costo_entrada
    producto.existencia = posterior
    db.add(MovimientoInventario(
        negocio_id=producto.negocio_id, id_producto=producto.id_producto, usuario_id=usuario_id,
        tipo=tipo, cantidad=delta, anterior=anterior, posterior=posterior,
        costo_unitario=costo_entrada if costo_entrada is not None else producto.costo_promedio,
        referencia_id=referencia_id, motivo=motivo,
    ))


def ajustar_stock(db: Session, producto_id: int, actor, cantidad: Decimal, tipo: str, motivo: str) -> Producto:
    producto = obtener_producto(db, producto_id, actor.negocio_id, bloquear=True)
    mover(db, producto, cantidad if tipo == "ENTRADA" else -cantidad, actor.id_usuario, "ajuste", motivo=motivo)
    return producto
