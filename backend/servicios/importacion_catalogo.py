"""Lectura acotada y validación de un catálogo antes de su alta."""
import csv
from io import BytesIO, StringIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from pydantic import ValidationError
from sqlalchemy import select

from backend.modelos import Categoria, Producto, UnidadMedida
from backend.servicios.excepciones import ErrorNegocio

LIMITE_ARCHIVO = 2 * 1024 * 1024
LIMITE_FILAS = 2000
CABECERAS = (
    "codigo", "nombre", "categoria", "precio_compra", "precio_venta", "stock",
    "stock_minimo", "stock_maximo", "modalidad", "unidad_base", "unidad_venta",
    "descripcion", "subcategoria",
)
OBLIGATORIAS = frozenset(CABECERAS[:5])


def plantilla():
    return "\ufeff" + ",".join(CABECERAS) + "\r\n"


def filas_excel(contenido):
    with ZipFile(BytesIO(contenido)) as archivo:
        if sum(fila.file_size for fila in archivo.infolist()) > 12 * 1024 * 1024:
            raise ErrorNegocio("El XLSX descomprimido supera el tamaño permitido.", "ARCHIVO_INVALIDO", 413)
    libro = load_workbook(BytesIO(contenido), read_only=True, data_only=False, keep_links=False)
    try:
        hoja = libro.active
        if hoja is None:
            return
        hoja.reset_dimensions()
        for fila in hoja.iter_rows(max_col=len(CABECERAS) + 1, values_only=False):
            yield [celda.value if celda.data_type != "f" else Formula for celda in fila]
    finally:
        libro.close()


Formula = object()


def filas_archivo(contenido, formato):
    if formato == "xlsx":
        yield from filas_excel(contenido)
        return
    texto = contenido.decode("utf-8-sig")
    cabecera = texto.partition("\n")[0]
    separador = ";" if ";" in cabecera else ","
    yield from csv.reader(StringIO(texto, newline=""), delimiter=separador, strict=True)


def leer_archivo(contenido, formato):
    try:
        filas = filas_archivo(contenido, formato)
        try:
            cabecera = [str(celda).strip().lower() if celda is not None else "" for celda in next(filas, ())]
            while cabecera and not cabecera[-1]:
                cabecera.pop()
            if (not OBLIGATORIAS.issubset(cabecera) or set(cabecera) - set(CABECERAS)
                    or len(cabecera) != len(set(cabecera))):
                raise ErrorNegocio("Usa los encabezados de la plantilla del catálogo.", "ARCHIVO_INVALIDO")
            datos = []
            for numero, fila in enumerate(filas, 2):
                if numero > LIMITE_FILAS + 1:
                    raise ErrorNegocio(f"El archivo admite hasta {LIMITE_FILAS} filas de productos.", "ARCHIVO_INVALIDO", 413)
                if not any(valor is not None and str(valor).strip() for valor in fila):
                    continue
                if any(valor is not None and str(valor).strip() for valor in fila[len(cabecera):]):
                    datos.append((numero, {}, ["Hay datos fuera de las columnas de la plantilla."]))
                    continue
                valores = dict(zip(cabecera, fila))
                if any(valor is Formula for valor in valores.values()):
                    datos.append((numero, {}, ["Reemplaza las fórmulas por valores."]))
                    continue
                if formato == "xlsx" and isinstance(valores.get("codigo"), (int, float)):
                    datos.append((numero, {}, ["Guarda el código como texto para conservar los ceros iniciales."]))
                    continue
                datos.append((numero, {k: str(v).strip() for k, v in valores.items()
                                       if v is not None and str(v).strip()}, []))
            if not datos:
                raise ErrorNegocio("El archivo no contiene productos.", "ARCHIVO_INVALIDO")
            return datos
        finally:
            filas.close()
    except (UnicodeDecodeError, csv.Error, BadZipFile, InvalidFileException, KeyError, ValueError, OSError, ParseError) as exc:
        raise ErrorNegocio("No se pudo leer el archivo. Usa un CSV UTF-8 o un XLSX válido.", "ARCHIVO_INVALIDO") from exc


def normalizar(texto):
    return texto.strip().lower()


def validar(db, actor, datos, esquema):
    categorias = {normalizar(nombre): identificador for nombre, identificador in
                  db.execute(select(Categoria.nombre, Categoria.id_categoria))}
    existentes = db.execute(select(Producto.codigo, Producto.nombre).where(Producto.negocio_id == actor.negocio_id)).all()
    vistos = {campo: {normalizar(fila[i]): None for fila in existentes}
              for i, campo in enumerate(("codigo", "nombre"))}
    dimensiones = dict(db.execute(select(UnidadMedida.codigo, UnidadMedida.dimension)).all())
    salida = []
    for numero, valores, errores in datos:
        if errores:
            salida.append((numero, valores, None, errores))
            continue
        for campo, registrados in vistos.items():
            original = valores.get(campo)
            if original:
                clave = normalizar(original)
                if clave in registrados:
                    anterior = registrados[clave]
                    errores.append(f"{campo}: duplicado en la fila {anterior}." if anterior else f"{campo}: ya existe en el catálogo.")
                else:
                    registrados[clave] = numero
        id_categoria = categorias.get(normalizar(valores.get("categoria", "")))
        if id_categoria is None:
            errores.append("categoria: crea la categoría antes de importar.")
        try:
            campos = {k: v for k, v in valores.items() if k != "categoria"}
            for k in ("precio_compra", "precio_venta", "stock", "stock_minimo", "stock_maximo"):
                if k in campos:
                    campos[k] = campos[k].replace(",", ".")
            producto = esquema.model_validate(campos | {"categoria_id": id_categoria or 0})
        except ValidationError as exc:
            errores.extend(f"{e['loc'][0]}: valor inválido." for e in exc.errors())
            producto = None
        if producto:
            base = dimensiones.get(producto.unidad_base)
            venta = dimensiones.get(producto.unidad_venta)
            requerida = {"unidad": "conteo", "peso": "peso", "volumen": "volumen"}.get(producto.modalidad)
            if not base or base != venta or (requerida and requerida != base):
                errores.append("modalidad: las unidades no corresponden al modo de venta.")
            if producto.stock_maximo is not None and producto.stock_maximo < producto.stock_minimo:
                errores.append("stock_maximo: debe ser mayor o igual al mínimo.")
        salida.append((numero, valores, producto, errores))
    return salida
