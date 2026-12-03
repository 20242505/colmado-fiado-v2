# Responsable: Miguelangel. Lógica de negocio: inventario, reposición inteligente, ventas, proveedores.
from app.servicios.servicio_reposicion import productos_a_reponer
from app.servicios.servicio_productos import (
    crear_categoria, listar_categorias, actualizar_categoria, eliminar_categoria,
    crear_producto, listar_productos, obtener_producto, actualizar_producto,
    eliminar_producto, consultar_stock, ajustar_stock,
)
from app.servicios.servicio_ventas import registrar_venta_contado, listar_ventas, obtener_venta
from app.servicios.servicio_proveedores import (
    crear_proveedor, listar_proveedores, obtener_proveedor, actualizar_proveedor,
    eliminar_proveedor, registrar_compra, listar_compras_proveedor, registrar_pago_proveedor,
)
