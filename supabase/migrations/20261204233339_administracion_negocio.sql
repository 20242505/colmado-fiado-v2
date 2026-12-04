INSERT INTO colmado.roles (nombre, descripcion)
VALUES ('inventario', 'Gestiona catálogo, categorías y existencias')
ON CONFLICT (nombre) DO NOTHING;

ALTER TABLE colmado.detalle_venta
    ADD COLUMN costo_unitario NUMERIC(12, 2) CHECK (costo_unitario >= 0);

UPDATE colmado.detalle_venta AS detalle
SET costo_unitario = producto.precio_compra
FROM colmado.productos AS producto
WHERE producto.id_producto = detalle.id_producto;

CREATE INDEX ix_ventas_usuario_fecha ON colmado.ventas (id_usuario, fecha DESC, id_venta DESC);
