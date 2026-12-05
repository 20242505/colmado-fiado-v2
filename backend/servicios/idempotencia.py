import hashlib
import json
from typing import Annotated

from fastapi import Header
from fastapi.encoders import jsonable_encoder
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert

from backend.modelos import SolicitudIdempotente
from backend.servicios.excepciones import ErrorNegocio

ClaveOperacion = Annotated[str | None, Header(alias="Idempotency-Key", min_length=8, max_length=100)]


def ejecutar(db, actor, operacion, clave, datos, escribir):
    # Los clientes anteriores pueden omitir la cabecera. El POS V3 la envía.
    if not clave:
        resultado = escribir()
        db.commit()
        return resultado

    payload = json.dumps(datos, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    huella = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    identidad = (actor.negocio_id, actor.id_usuario, operacion, clave)
    tabla = SolicitudIdempotente
    entrada = insert(tabla).values(
        negocio_id=identidad[0], usuario_id=identidad[1], operacion=operacion, clave=clave, huella=huella,
    ).on_conflict_do_nothing().returning(tabla.clave)

    if db.scalar(entrada) is None:
        previa = db.get(tabla, identidad)
        if previa.huella != huella:
            raise ErrorNegocio("Esta clave ya se usó con datos distintos.", "IDEMPOTENCIA_CONFLICTO", 409)
        return previa.resultado

    resultado = jsonable_encoder(escribir())
    db.execute(update(tabla).where(
        tabla.negocio_id == identidad[0], tabla.usuario_id == identidad[1],
        tabla.operacion == operacion, tabla.clave == clave,
    ).values(resultado=resultado))
    db.commit()
    return resultado
