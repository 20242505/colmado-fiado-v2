from dataclasses import dataclass
from decimal import Decimal
from typing import Annotated, Literal
import re

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select

from backend.modelos import CodigoBarras, PresentacionProducto, Producto, UnidadMedida
from backend.servicios import precision
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError

CantidadPositiva = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=6)]
CantidadPositivaOAcotada = Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=6)]
Modalidad = Literal["unidad", "peso", "volumen", "presentacion"]
SeparadoresCodigo = Literal["code128", "ean13", "ean8", "upca"]


class Pesaje(BaseModel):
    neto: CantidadPositiva
    unidad: str = Field(max_length=12)
    fuente: Literal["manual", "electronico", "etiqueta"]
    tara: CantidadPositivaOAcotada = Decimal(0)
    bruto: CantidadPositiva | None = None
    neto_reportado: bool = False

    @model_validator(mode="after")
    def verificar_medicion(self):
        if self.neto_reportado and (self.tara or self.bruto is not None):
            raise ValueError("La balanza ya informó el peso neto.")
        if self.bruto is not None and self.bruto - self.tara != self.neto:
            raise ValueError("El bruto menos la tara debe corresponder al peso neto.")
        if self.bruto is None and self.tara:
            raise ValueError("Indica el peso bruto al registrar una tara.")
        return self


class DatosLinea(BaseModel):
    cantidad: CantidadPositiva
    unidad: str | None = Field(default=None, max_length=12)
    presentacion_id: int | None = Field(default=None, gt=0)
    codigo_escaneado: str | None = Field(default=None, max_length=80)
    pesaje: Pesaje | None = None


@dataclass(frozen=True)
class Seleccion:
    base: Decimal
    comercial: Decimal
    unidad: str
    precio: Decimal
    subtotal: Decimal


def unidad(db, codigo):
    resultado = db.get(UnidadMedida, codigo)
    if resultado is None:
        raise ErrorNegocio("Selecciona una unidad registrada.", "UNIDAD_INVALIDA")
    return resultado


def configurar_medidas(db, modalidad, base, venta):
    dimension = {"unidad": "conteo", "peso": "peso", "volumen": "volumen"}.get(modalidad)
    origen = unidad(db, base)
    destino = unidad(db, venta)
    if origen.dimension != destino.dimension or (dimension and origen.dimension != dimension):
        raise ErrorNegocio("Las dos unidades deben corresponder a la modalidad.", "UNIDAD_INVALIDA")


def convertir(db, valor, desde, hacia):
    if desde == hacia:
        return valor
    origen = unidad(db, desde)
    destino = unidad(db, hacia)
    if origen.dimension != destino.dimension:
        raise ErrorNegocio("Las unidades no son compatibles.", "UNIDAD_INVALIDA")
    return valor * origen.factor / destino.factor


def presentacion(db, producto, presentacion_id):
    fila = db.get(PresentacionProducto, presentacion_id) if presentacion_id else None
    if fila is None or fila.id_producto != producto.id_producto or fila.negocio_id != producto.negocio_id:
        raise ErrorNegocio("Selecciona una presentación del producto.", "PRESENTACION_INVALIDA")
    return fila


def precio_presentacion(db, producto, paquete):
    if paquete.precio_venta is not None:
        return paquete.precio_venta
    return precision.dinero(producto.precio_venta * convertir(
        db, paquete.cantidad_base, producto.unidad_base, producto.unidad_venta,
    ))


def validar_codigo(db, producto, linea):
    if not linea.codigo_escaneado:
        return
    codigo = codigo_registrado(db, producto.negocio_id, linea.codigo_escaneado)
    if codigo:
        if codigo.id_producto != producto.id_producto or codigo.id_presentacion != linea.presentacion_id:
            raise ErrorNegocio("El código no corresponde al producto y su presentación.", "CODIGO_INVALIDO")
    elif linea.codigo_escaneado.lower() != producto.codigo.lower():
        raise ErrorNegocio("El código no corresponde al producto.", "CODIGO_INVALIDO")


def preparar_venta(db, producto, linea):
    validar_codigo(db, producto, linea)
    modalidad = producto.modalidad
    formato = None
    precio = producto.precio_venta
    comercial = linea.cantidad
    unidad_comercial = linea.unidad or producto.unidad_venta
    if modalidad == "peso":
        if linea.pesaje is None or linea.pesaje.neto != comercial:
            raise ErrorNegocio("Confirma el peso neto para agregar el producto.", "PESO_REQUERIDO")
        unidad_comercial = linea.pesaje.unidad
    elif linea.pesaje is not None:
        raise ErrorNegocio("Este producto usa cantidad o volumen.", "UNIDAD_INVALIDA")

    if (modalidad in {"unidad", "presentacion"} or linea.presentacion_id is not None) and comercial != comercial.to_integral_value():
        raise ErrorNegocio("La cantidad de unidades o paquetes debe ser entera.", "CANTIDAD_INVALIDA")

    if modalidad == "presentacion" or linea.presentacion_id is not None:
        if modalidad == "peso":
            raise ErrorNegocio("La venta por peso requiere una unidad de medida.", "UNIDAD_INVALIDA")
        formato = presentacion(db, producto, linea.presentacion_id)
        base = precision.cantidad(comercial * formato.cantidad_base)
        unidad_comercial = formato.nombre
        precio = precio_presentacion(db, producto, formato)
        subtotal = precision.dinero(comercial * precio)
    else:
        base = precision.cantidad(convertir(db, comercial, unidad_comercial, producto.unidad_base))
        vendida = convertir(db, comercial, unidad_comercial, producto.unidad_venta)
        subtotal = precision.dinero(vendida * precio)
    if base <= 0:
        raise ErrorNegocio("La cantidad está por debajo de la precisión admitida.", "CANTIDAD_INVALIDA")
    return Seleccion(base, comercial, unidad_comercial, precio, subtotal)


def generar_codigo_interno(db, producto):
    db.add(CodigoBarras(
        negocio_id=producto.negocio_id, codigo=f"MC{producto.id_producto:010d}",
        id_producto=producto.id_producto, formato="code128", es_interno=True,
    ))


def normalizar_codigo(codigo, formato):
    valor = codigo.strip()
    if formato == "code128":
        if not re.fullmatch(r"[ -~]{1,80}", valor) or re.fullmatch(r"MC[0-9]{10}", valor, re.I):
            raise ErrorNegocio("Código inválido o reservado para el sistema.", "CODIGO_INVALIDO")
        return valor
    esperado = {"ean13": 13, "ean8": 8, "upca": 12}[formato]
    if not re.fullmatch(rf"[0-9]{{{esperado}}}", valor):
        raise ErrorNegocio("El código no tiene la longitud requerida.", "CODIGO_INVALIDO")
    suma = sum(int(n) * (3 if i % 2 == 0 else 1) for i, n in enumerate(reversed(valor[:-1])))
    if (10 - suma % 10) % 10 != int(valor[-1]):
        raise ErrorNegocio("El dígito de control del código no coincide.", "CODIGO_INVALIDO")
    return valor


def codigo_registrado(db, negocio_id, codigo):
    encontrado = db.get(CodigoBarras, (negocio_id, codigo))
    if encontrado is not None:
        return encontrado
    if re.fullmatch(r"0[0-9]{12}", codigo):
        alterno, tipo = codigo[1:], "upca"
    elif re.fullmatch(r"[0-9]{12}", codigo):
        alterno, tipo = "0" + codigo, "ean13"
    else:
        return None
    return db.scalar(select(CodigoBarras).where(
        CodigoBarras.negocio_id == negocio_id, CodigoBarras.codigo == alterno, CodigoBarras.formato == tipo,
    ))


def buscar_codigo(db, negocio_id, codigo):
    encontrado = codigo_registrado(db, negocio_id, codigo)
    consulta = select(Producto).where(Producto.negocio_id == negocio_id, Producto.activo)
    if encontrado is None:
        consulta = consulta.where(func.lower(Producto.codigo) == codigo.lower())
    else:
        consulta = consulta.where(Producto.id_producto == encontrado.id_producto)
    producto = db.scalar(consulta)
    if producto is None:
        raise NoEncontradoError("Código desconocido o producto fuera de venta.")
    return producto, encontrado
