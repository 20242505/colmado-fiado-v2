ALTER TABLE colmado.mediciones_peso
    ADD COLUMN tara numeric(18,6) NOT NULL DEFAULT 0 CHECK (tara >= 0),
    ADD COLUMN bruto numeric(18,6) CHECK (bruto > 0),
    ADD COLUMN neto_reportado boolean NOT NULL DEFAULT false,
    ADD COLUMN registrada timestamptz NOT NULL DEFAULT now(),
    ADD CONSTRAINT medicion_coherente CHECK (
        (neto_reportado AND tara = 0 AND bruto IS NULL)
        OR (NOT neto_reportado AND ((bruto IS NULL AND tara = 0) OR (bruto IS NOT NULL AND neto = bruto - tara)))
    );
