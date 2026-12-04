# Responsable: Pedro Eusebio. Modelos ORM: usuarios, roles, gastos, cierres_diarios (y lo que el cierre lee de ventas/abonos).
# Mapean las tablas de db/schema.sql (fuente de verdad); no crear columnas nuevas aqui.
from sqlalchemy import Column, Integer, String, Numeric, DateTime, Date, Boolean
from sqlalchemy.sql import func

from app.datos import Base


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
    fecha_creacion = Column(DateTime, server_default=func.sysutcdatetime())


class Venta(Base):
    __tablename__ = "ventas"

    id_venta = Column(Integer, primary_key=True)
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
    tipo = Column(String(10), nullable=False)  # 'contado' o 'fiado'
    id_cliente = Column(Integer)
    id_usuario = Column(Integer, nullable=False)
    total = Column(Numeric(12, 2), nullable=False)
    excede_limite = Column(Boolean, nullable=False, default=False)
    autorizada_por = Column(Integer)
    nota = Column(String(250))


class DetalleVenta(Base):
    __tablename__ = "detalle_venta"

    id_detalle_venta = Column(Integer, primary_key=True)
    id_venta = Column(Integer, nullable=False)
    id_producto = Column(Integer, nullable=False)
    cantidad = Column(Integer, nullable=False)


class Producto(Base):
    # Solo lo que el cierre necesita para el costo de la mercancía vendida.
    __tablename__ = "productos"

    id_producto = Column(Integer, primary_key=True)
    precio_compra = Column(Numeric(12, 2), nullable=False)


class Abono(Base):
    __tablename__ = "abonos"

    id_abono = Column(Integer, primary_key=True)
    id_cliente = Column(Integer, nullable=False)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
    monto = Column(Numeric(12, 2), nullable=False)
    nota = Column(String(250))


class Gasto(Base):
    __tablename__ = "gastos"

    id_gasto = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, nullable=False)
    fecha = Column(DateTime, server_default=func.sysutcdatetime())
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
    fecha_registro = Column(DateTime, server_default=func.sysutcdatetime())
