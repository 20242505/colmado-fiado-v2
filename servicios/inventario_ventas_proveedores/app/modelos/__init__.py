# Responsable: Miguelangel. Modelos ORM: productos, categorias, ventas, detalle_venta, proveedores, compras, detalle_compra, pagos_proveedor.
# Mapean las tablas de db/schema.sql (fuente de verdad); no crear columnas nuevas aqui.
from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.sql import func
from app.datos import Base

class Categoria(Base):
    __tablename__ = "categorias"
    id_categoria = Column(Integer, primary_key=True)
    nombre = Column(String(60), nullable=False, unique=True)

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
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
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
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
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
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
    monto = Column(Numeric(12, 2), nullable=False)
    nota = Column(String(250), nullable=True)
