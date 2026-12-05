-- MVP operativo: pedidos cotizados, no ventas contabilizadas ni reservas de stock.
CREATE TABLE colmado.delivery_zones (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL REFERENCES colmado.negocios(id_negocio),
    nombre varchar(80) NOT NULL,
    tarifa numeric(12,2) NOT NULL CHECK (tarifa >= 0),
    activo boolean NOT NULL DEFAULT true,
    UNIQUE (negocio_id,id), UNIQUE (negocio_id,nombre)
);
CREATE TABLE colmado.delivery_repartidores (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL REFERENCES colmado.negocios(id_negocio),
    nombre varchar(100) NOT NULL,
    telefono varchar(20) NOT NULL,
    vehiculo varchar(10) NOT NULL CHECK (vehiculo IN ('moto','carro')),
    activo boolean NOT NULL DEFAULT true,
    UNIQUE (negocio_id,id)
);
CREATE TABLE colmado.deliveries (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL REFERENCES colmado.negocios(id_negocio),
    usuario_id integer NOT NULL,
    cliente_id integer NOT NULL REFERENCES colmado.clientes(id_cliente),
    zona_id integer NOT NULL,
    repartidor_id integer,
    telefono varchar(20) NOT NULL,
    direccion varchar(200) NOT NULL,
    referencia varchar(200),
    notas varchar(250),
    pago varchar(20) NOT NULL CHECK (pago IN ('contra_entrega','fiado','tarjeta','transferencia')),
    subtotal numeric(14,2) NOT NULL CHECK (subtotal >= 0),
    tarifa numeric(12,2) NOT NULL CHECK (tarifa >= 0),
    estado varchar(20) NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','preparacion','listo','asignado','en_ruta','entregado','cancelado','fallido')),
    urgente boolean NOT NULL DEFAULT false,
    token varchar(64) NOT NULL UNIQUE,
    creado timestamptz NOT NULL DEFAULT now(),
    actualizado timestamptz NOT NULL DEFAULT now(),
    UNIQUE (negocio_id,id),
    FOREIGN KEY (negocio_id,usuario_id) REFERENCES colmado.usuarios(negocio_id,id_usuario),
    FOREIGN KEY (negocio_id,zona_id) REFERENCES colmado.delivery_zones(negocio_id,id),
    FOREIGN KEY (negocio_id,repartidor_id) REFERENCES colmado.delivery_repartidores(negocio_id,id)
);
CREATE INDEX ix_delivery_cola ON colmado.deliveries (negocio_id,estado,urgente DESC,creado,id);
CREATE TABLE colmado.delivery_items (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL,
    delivery_id integer NOT NULL,
    producto_id integer NOT NULL,
    nombre varchar(100) NOT NULL,
    cantidad numeric(18,6) NOT NULL CHECK (cantidad > 0),
    unidad varchar(30) NOT NULL,
    subtotal numeric(14,2) NOT NULL CHECK (subtotal >= 0),
    pesaje jsonb,
    requiere_peso boolean NOT NULL,
    CHECK (NOT requiere_peso OR pesaje IS NOT NULL),
    FOREIGN KEY (negocio_id,delivery_id) REFERENCES colmado.deliveries(negocio_id,id),
    FOREIGN KEY (negocio_id,producto_id) REFERENCES colmado.productos(negocio_id,id_producto)
);
CREATE INDEX ix_delivery_items_pedido ON colmado.delivery_items (negocio_id,delivery_id);
CREATE TABLE colmado.delivery_eventos (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL,
    delivery_id integer NOT NULL,
    usuario_id integer NOT NULL,
    anterior varchar(20),
    nuevo varchar(20) NOT NULL,
    motivo varchar(250),
    fecha timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (negocio_id,delivery_id) REFERENCES colmado.deliveries(negocio_id,id),
    FOREIGN KEY (negocio_id,usuario_id) REFERENCES colmado.usuarios(negocio_id,id_usuario)
);
CREATE INDEX ix_delivery_eventos_pedido ON colmado.delivery_eventos (negocio_id,delivery_id,id);
-- El API privado usa colmado_runtime; los perfiles de aplicación se comprueban en FastAPI.
DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['delivery_zones','delivery_repartidores','deliveries','delivery_items','delivery_eventos'] LOOP
  EXECUTE format('ALTER TABLE colmado.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('REVOKE ALL ON colmado.%I FROM PUBLIC, anon, authenticated',t);
  EXECUTE format('CREATE POLICY runtime_only ON colmado.%I TO colmado_runtime USING (true) WITH CHECK (true)',t);
 END LOOP;
END $$;
GRANT SELECT, INSERT, UPDATE ON colmado.delivery_zones, colmado.delivery_repartidores, colmado.deliveries TO colmado_runtime;
GRANT SELECT, INSERT ON colmado.delivery_items, colmado.delivery_eventos TO colmado_runtime;
GRANT USAGE ON SEQUENCE colmado.delivery_zones_id_seq, colmado.delivery_repartidores_id_seq, colmado.deliveries_id_seq, colmado.delivery_items_id_seq, colmado.delivery_eventos_id_seq TO colmado_runtime;
