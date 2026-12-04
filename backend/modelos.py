# Responsable: Miguelangel. Modelos ORM: productos, categorias, ventas, detalle_venta, proveedores, compras, detalle_compra, pagos_proveedor.
# Mapean las tablas de la migración de Supabase.
from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.sql import func
from backend.datos import Base

class Categoria(Base):
    __tablename__ = "categorias"
    id_categoria = Column(Integer, primary_key=True)
    nombre = Column(String(60), nullable=False, unique=True)


class Configuracion(Base):
    __tablename__ = "configuracion"
    clave = Column(String(50), primary_key=True)
    valor = Column(String(200), nullable=False)


class Cliente(Base):
    __tablename__ = "clientes"
    id_cliente = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    cedula = Column(String(13))
    telefono = Column(String(20))
    direccion = Column(String(200))
    limite_credito = Column(Numeric(12, 2), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)
    fecha_registro = Column(DateTime(timezone=True), server_default=func.now())

class Producto(Base):
    __tablename__ = "productos"
    id_producto = Column(Integer, primary_key=True)
    codigo = Column(String(30), nullable=False, unique=True)
    nombre = Column(String(100), nullable=False)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=False)
    precio_compra = Column(Numeric(12, 2), nullable=False)
    precio_venta = Column(Numeric(12, 2), nullable=False)
    existencia = Column(Integer, nullable=False, default=0)
    existencia_minima = Column(Integer, nullable=False, default=0)
    activo = Column(Boolean, nullable=False, default=True)

class Venta(Base):
    __tablename__ = "ventas"
    id_venta = Column(Integer, primary_key=True)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    tipo = Column(String(10), nullable=False)  # 'contado' o 'fiado'
    id_cliente = Column(Integer, nullable=True)
    id_usuario = Column(Integer, nullable=False)
    total = Column(Numeric(12, 2), nullable=False)
    excede_limite = Column(Boolean, nullable=False, default=False)
    autorizada_por = Column(Integer, nullable=True)
    nota = Column(String(250), nullable=True)

class DetalleVenta(Base):
    __tablename__ = "detalle_venta"
    id_detalle_venta = Column(Integer, primary_key=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(Numeric(12, 2), nullable=False)
    costo_unitario = Column(Numeric(12, 2))
    subtotal = Column(Numeric(12, 2), nullable=False)

class Proveedor(Base):
    __tablename__ = "proveedores"
    id_proveedor = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    contacto = Column(String(100), nullable=True)
    telefono = Column(String(20), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)

class Compra(Base):
    __tablename__ = "compras"
    id_compra = Column(Integer, primary_key=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id_proveedor"), nullable=False)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    total = Column(Numeric(12, 2), nullable=False)
    estado_pago = Column(String(10), nullable=False, default="pendiente")  # pendiente | parcial | pagada
    fecha_vencimiento = Column(Date, nullable=True)

class DetalleCompra(Base):
    __tablename__ = "detalle_compra"
    id_detalle_compra = Column(Integer, primary_key=True)
    id_compra = Column(Integer, ForeignKey("compras.id_compra"), nullable=False)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False)
    cantidad = Column(Integer, nullable=False)
    costo_unitario = Column(Numeric(12, 2), nullable=False)
    subtotal = Column(Numeric(12, 2), nullable=False)

class PagoProveedor(Base):
    __tablename__ = "pagos_proveedor"
    id_pago_proveedor = Column(Integer, primary_key=True)
    id_compra = Column(Integer, ForeignKey("compras.id_compra"), nullable=False)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    monto = Column(Numeric(12, 2), nullable=False)
    nota = Column(String(250), nullable=True)


class Rol(Base):
    __tablename__ = "roles"

    id_rol = Column(Integer, primary_key=True)
    nombre = Column(String(30), nullable=False)
    descripcion = Column(String(200))


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    nombre_usuario = Column(String(50), nullable=False)
    clave_hash = Column(String(255), nullable=False)
    id_rol = Column(Integer, nullable=False)
    activo = Column(Boolean, nullable=False, default=True)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now())


class Abono(Base):
    __tablename__ = "abonos"

    id_abono = Column(Integer, primary_key=True)
    id_cliente = Column(Integer, nullable=False)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    monto = Column(Numeric(12, 2), nullable=False)
    nota = Column(String(250))


class Gasto(Base):
    __tablename__ = "gastos"

    id_gasto = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    descripcion = Column(String(200), nullable=False)
    tipo = Column(String(10), nullable=False, default="negocio")  # 'negocio' o 'casa'
    monto = Column(Numeric(12, 2), nullable=False)


class CierreDiario(Base):
    __tablename__ = "cierres_diarios"

    id_cierre = Column(Integer, primary_key=True)
    fecha = Column(Date, nullable=False, unique=True)
    id_usuario = Column(Integer, nullable=False)
    total_ventas_contado = Column(Numeric(12, 2), nullable=False, default=0)
    total_ventas_fiado = Column(Numeric(12, 2), nullable=False, default=0)
    total_abonos = Column(Numeric(12, 2), nullable=False, default=0)
    total_gastos = Column(Numeric(12, 2), nullable=False, default=0)
    costo_mercancia = Column(Numeric(12, 2), nullable=False, default=0)
    ganancia = Column(Numeric(12, 2), nullable=False, default=0)
    efectivo_esperado = Column(Numeric(12, 2), nullable=False, default=0)
    efectivo_contado = Column(Numeric(12, 2))
    diferencia = Column(Numeric(12, 2))
    observaciones = Column(String(250))
    fecha_registro = Column(DateTime(timezone=True), server_default=func.now())


class Sesion(Base):
    __tablename__ = "sesiones"
    token_hash = Column(String(64), primary_key=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    vence_en = Column(DateTime(timezone=True), nullable=False)


class IntentoLogin(Base):
    __tablename__ = "intentos_login"
    clave = Column(String(64), primary_key=True)
    intentos = Column(Integer, nullable=False)
    vence_en = Column(DateTime(timezone=True), nullable=False)
