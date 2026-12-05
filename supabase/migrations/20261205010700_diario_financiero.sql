ALTER TABLE colmado.usuarios ADD UNIQUE (negocio_id,id_usuario);

CREATE TABLE colmado.cuentas_contables (
    id_cuenta integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL REFERENCES colmado.negocios(id_negocio),
    codigo varchar(20) NOT NULL,
    nombre varchar(80) NOT NULL,
    clase varchar(10) NOT NULL CHECK (clase IN ('activo','pasivo','patrimonio','ingreso','costo','gasto')),
    tipo_financiero varchar(12),
    limite_credito numeric(16,2) CHECK (limite_credito > 0),
    fecha_apertura date NOT NULL,
    activa boolean NOT NULL DEFAULT true,
    UNIQUE (negocio_id,id_cuenta),
    CHECK (tipo_financiero IS NULL OR
        (tipo_financiero IN ('caja','banco','billetera') AND clase = 'activo') OR
        (tipo_financiero IN ('tarjeta','prestamo') AND clase = 'pasivo')),
    CHECK (limite_credito IS NULL OR (tipo_financiero IS NOT NULL AND tipo_financiero = 'tarjeta'))
);
CREATE UNIQUE INDEX ux_cuenta_codigo ON colmado.cuentas_contables (negocio_id,lower(codigo));

CREATE TABLE colmado.asientos_contables (
    id_asiento bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL REFERENCES colmado.negocios(id_negocio),
    tipo varchar(15) NOT NULL CHECK (tipo IN (
        'apertura','ingreso','egreso','transferencia','aporte','retiro','desembolso','pago_deuda','reversion')),
    fecha date NOT NULL,
    registrado timestamptz NOT NULL DEFAULT now(),
    transaccion xid8 NOT NULL DEFAULT pg_current_xact_id(),
    descripcion varchar(240) NOT NULL,
    referencia varchar(120),
    usuario_id integer NOT NULL,
    reversion_de bigint,
    UNIQUE (negocio_id,id_asiento),
    UNIQUE (negocio_id,reversion_de),
    CHECK ((tipo = 'reversion') = (reversion_de IS NOT NULL)),
    FOREIGN KEY (negocio_id,usuario_id) REFERENCES colmado.usuarios(negocio_id,id_usuario),
    FOREIGN KEY (negocio_id,reversion_de) REFERENCES colmado.asientos_contables(negocio_id,id_asiento)
);
CREATE UNIQUE INDEX ux_asiento_apertura ON colmado.asientos_contables (negocio_id) WHERE tipo = 'apertura';
CREATE INDEX ix_asientos_fecha ON colmado.asientos_contables (negocio_id,fecha DESC,id_asiento DESC);

CREATE TABLE colmado.detalle_asiento (
    id_detalle bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    negocio_id integer NOT NULL,
    asiento_id bigint NOT NULL,
    cuenta_id integer NOT NULL,
    debe numeric(16,2) NOT NULL DEFAULT 0 CHECK (debe >= 0),
    haber numeric(16,2) NOT NULL DEFAULT 0 CHECK (haber >= 0),
    CHECK ((debe > 0) <> (haber > 0)),
    UNIQUE (negocio_id,asiento_id,cuenta_id),
    FOREIGN KEY (negocio_id,asiento_id) REFERENCES colmado.asientos_contables(negocio_id,id_asiento),
    FOREIGN KEY (negocio_id,cuenta_id) REFERENCES colmado.cuentas_contables(negocio_id,id_cuenta)
);
CREATE INDEX ix_detalle_asiento_cuenta ON colmado.detalle_asiento (negocio_id,cuenta_id,asiento_id);

CREATE FUNCTION colmado.validar_alta_detalle() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM colmado.asientos_contables
        WHERE negocio_id = NEW.negocio_id AND id_asiento = NEW.asiento_id
          AND transaccion = pg_current_xact_id()
    ) THEN
        RAISE EXCEPTION 'El asiento ya quedó registrado.' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER insertar_detalle_en_transaccion
BEFORE INSERT ON colmado.detalle_asiento FOR EACH ROW
EXECUTE FUNCTION colmado.validar_alta_detalle();

CREATE FUNCTION colmado.validar_cuadre_asiento() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM colmado.detalle_asiento
        WHERE negocio_id = NEW.negocio_id AND asiento_id = NEW.id_asiento
        HAVING count(*) >= 2 AND sum(debe) = sum(haber)
    ) THEN
        RAISE EXCEPTION 'El asiento contable debe cuadrar.' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;

CREATE CONSTRAINT TRIGGER asientos_cuadrados
AFTER INSERT ON colmado.asientos_contables DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION colmado.validar_cuadre_asiento();

REVOKE ALL ON FUNCTION colmado.validar_alta_detalle(), colmado.validar_cuadre_asiento() FROM PUBLIC;
GRANT SELECT, INSERT ON colmado.cuentas_contables, colmado.detalle_asiento TO colmado_runtime;
GRANT SELECT ON colmado.asientos_contables TO colmado_runtime;
GRANT INSERT (negocio_id,tipo,fecha,descripcion,referencia,usuario_id,reversion_de)
    ON colmado.asientos_contables TO colmado_runtime;
GRANT USAGE ON SEQUENCE colmado.cuentas_contables_id_cuenta_seq,
    colmado.asientos_contables_id_asiento_seq, colmado.detalle_asiento_id_detalle_seq TO colmado_runtime;
