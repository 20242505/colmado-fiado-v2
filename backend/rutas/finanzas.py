from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, dueno_actual
from backend.datos import get_db
from backend.servicios import finanzas
from backend.servicios.excepciones import ErrorNegocio
from backend.servicios.idempotencia import ClaveOperacion, ejecutar
from backend.servicios.jornada import hoy_rd

router = APIRouter(prefix="/finanzas", tags=["Finanzas"], dependencies=[Depends(dueno_actual)])
Clase = Literal["activo", "pasivo", "patrimonio", "ingreso", "costo", "gasto"]
TipoCuenta = Literal["caja", "banco", "billetera", "tarjeta", "prestamo"]
TipoMovimiento = Literal["ingreso", "egreso", "transferencia", "aporte", "retiro", "desembolso", "pago_deuda"]
TipoAsiento = TipoMovimiento | Literal["apertura", "reversion"]
Positivo = Annotated[Decimal, Field(gt=0, max_digits=16, decimal_places=2)]
NoNegativo = Annotated[Decimal, Field(ge=0, max_digits=16, decimal_places=2)]
Identificador = Annotated[int, Field(gt=0)]


class AltaCuenta(BaseModel):
    codigo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20, pattern=r"^[a-zA-Z0-9._-]+$")]
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    clase: Clase
    tipo_financiero: TipoCuenta | None = None
    limite_credito: Positivo | None = None
    fecha_apertura: date


class DescripcionAsiento(BaseModel):
    fecha: date
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=240)]
    referencia: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)] | None = None


class Partida(BaseModel):
    cuenta_id: Identificador
    debe: NoNegativo = finanzas.CERO
    haber: NoNegativo = finanzas.CERO

    @model_validator(mode="after")
    def un_lado(self):
        if bool(self.debe) == bool(self.haber):
            raise ValueError("Indica un débito o un crédito.")
        return self


class Apertura(DescripcionAsiento):
    referencia: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    partidas: list[Partida] = Field(min_length=2, max_length=200)


class Movimiento(DescripcionAsiento):
    tipo: TipoMovimiento
    monto: Positivo
    debito_id: Identificador
    credito_id: Identificador


def escribir(db, actor, operacion, clave, datos, registro):
    if not clave:
        raise ErrorNegocio("Indica una clave para identificar la operación.", "IDEMPOTENCIA_REQUERIDA")
    return ejecutar(db, actor, operacion, clave, datos.model_dump(mode="json"), registro)


def cuenta_a_dict(cuenta, saldo=finanzas.CERO, inicial=finanzas.CERO):
    signo = 1 if cuenta.clase in finanzas.CLASES_DEUDORAS else -1
    saldo *= signo
    disponible = max(finanzas.CERO, cuenta.limite_credito - saldo) if cuenta.limite_credito is not None else None
    return {"id": cuenta.id_cuenta, "codigo": cuenta.codigo, "nombre": cuenta.nombre, "clase": cuenta.clase,
            "tipo_financiero": cuenta.tipo_financiero, "fecha_apertura": cuenta.fecha_apertura,
            "activa": cuenta.activa, "saldo": str(saldo), "saldo_inicial": str(inicial * signo),
            "limite_credito": str(cuenta.limite_credito) if cuenta.limite_credito is not None else None,
            "credito_disponible": str(disponible) if disponible is not None else None}


def asiento_a_dict(asiento):
    return {"id": asiento.id_asiento, "tipo": asiento.tipo, "fecha": asiento.fecha, "registrado": asiento.registrado,
            "descripcion": asiento.descripcion, "referencia": asiento.referencia,
            "usuario_id": asiento.usuario_id, "reversion_de": asiento.reversion_de}


@router.get("/resumen")
def resumen(corte: date | None = None, db: Session = Depends(get_db), actor: UsuarioActual = Depends(dueno_actual)):
    fecha = corte or hoy_rd()
    finanzas.fecha_valida(fecha)
    cuentas = finanzas.saldos(db, actor.negocio_id, fecha)
    liquidez = sum((saldo for c, saldo, _ in cuentas if c.tipo_financiero in finanzas.LIQUIDAS), finanzas.CERO)
    obligaciones = sum((-saldo for c, saldo, _ in cuentas if c.tipo_financiero in finanzas.DEUDAS), finanzas.CERO)
    apertura = finanzas.apertura_diario(db, actor.negocio_id)
    return {"fecha": fecha, "moneda": "DOP", "liquidez": str(liquidez), "obligaciones_financieras": str(obligaciones),
            "apertura": asiento_a_dict(apertura) if apertura else None,
            "cuentas": [cuenta_a_dict(*fila) for fila in cuentas]}


@router.post("/cuentas", status_code=201)
def alta_cuenta(datos: AltaCuenta, db: Session = Depends(get_db), actor: UsuarioActual = Depends(dueno_actual),
                clave: ClaveOperacion = None):
    return escribir(db, actor, "alta_finanzas", clave, datos, lambda: cuenta_a_dict(finanzas.crear_cuenta(db, actor, datos)))


@router.post("/apertura", status_code=201)
def apertura(datos: Apertura, db: Session = Depends(get_db), actor: UsuarioActual = Depends(dueno_actual),
             clave: ClaveOperacion = None):
    return escribir(db, actor, "abrir_diario", clave, datos, lambda: asiento_a_dict(finanzas.apertura(db, actor, datos)))


@router.post("/movimientos", status_code=201)
def crear_movimiento(datos: Movimiento, db: Session = Depends(get_db), actor: UsuarioActual = Depends(dueno_actual),
                     clave: ClaveOperacion = None):
    return escribir(db, actor, "movimiento_finanzas", clave, datos, lambda: asiento_a_dict(finanzas.registrar(db, actor, datos)))


@router.post("/movimientos/{id_asiento}/revertir", status_code=201)
def revertir(id_asiento: int, datos: DescripcionAsiento, db: Session = Depends(get_db),
             actor: UsuarioActual = Depends(dueno_actual), clave: ClaveOperacion = None):
    return escribir(db, actor, f"revertir_fin:{id_asiento}", clave, datos,
                    lambda: asiento_a_dict(finanzas.revertir(db, actor, id_asiento, datos)))


@router.get("/movimientos")
def historial(desde: date | None = None, hasta: date | None = None, tipo: TipoAsiento | None = None,
              cuenta_id: int | None = Query(default=None, gt=0), anterior: int | None = Query(default=None, gt=0),
              limite: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db),
              actor: UsuarioActual = Depends(dueno_actual)):
    fin = hasta or hoy_rd()
    finanzas.fecha_valida(fin)
    if desde and desde > fin:
        raise ErrorNegocio("La fecha inicial debe ser igual o anterior a la final.", "FECHA_INVALIDA")
    filas, siguiente = finanzas.movimientos(db, actor.negocio_id, desde, fin, tipo, cuenta_id, anterior, limite)
    return {"siguiente": siguiente, "data": [
        asiento_a_dict(asiento) | {"partidas": [{"cuenta_id": p.cuenta_id, "debe": str(p.debe), "haber": str(p.haber)}
                                                for p in partidas]} for asiento, partidas in filas
    ]}
