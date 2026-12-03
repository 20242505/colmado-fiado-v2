# Responsable: Miguelangel. Punto de entrada FastAPI (app, CORS, puerto 5002, rutas incluidas).
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.rutas import productos, proveedores, ventas
from app.servicios.excepciones import ErrorNegocio

app = FastAPI(title="Servicio Inventario, Ventas y Proveedores")
log = logging.getLogger("inventario")

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
                   allow_methods=["*"], allow_headers=["*"])


# Todos los errores salen como {codigo, mensaje}, igual que el servicio de fiado.
def _error(estado: int, codigo: str, mensaje: str) -> JSONResponse:
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje})


@app.exception_handler(ErrorNegocio)
async def error_negocio(_: Request, exc: ErrorNegocio):
    return _error(exc.estado, exc.codigo, exc.mensaje)


@app.exception_handler(IntegrityError)
async def error_integridad(_: Request, exc: IntegrityError):
    texto = str(exc.orig).upper()
    if "UNIQUE" in texto or "DUPLICATE" in texto:
        return _error(409, "DUPLICADO", "Ya existe un registro con ese código o nombre.")
    if "FOREIGN KEY" in texto:
        return _error(400, "REFERENCIA_INVALIDA",
                      "El usuario, la categoría o el producto indicado no existe, "
                      "o el registro está en uso y no se puede borrar.")
    log.exception("Error de integridad no clasificado")
    return _error(400, "DATOS_INVALIDOS", "Los datos no cumplen las reglas de la base de datos.")


@app.exception_handler(RequestValidationError)
async def error_validacion(_: Request, exc: RequestValidationError):
    primero = exc.errors()[0]
    campo = ".".join(str(p) for p in primero["loc"] if p != "body")
    return _error(422, "DATOS_INVALIDOS", f"{campo}: {primero['msg']}")


@app.exception_handler(StarletteHTTPException)
async def error_http(_: Request, exc: StarletteHTTPException):
    return _error(exc.status_code, "NO_ENCONTRADO" if exc.status_code == 404 else "ERROR_HTTP", str(exc.detail))


@app.exception_handler(Exception)
async def error_inesperado(_: Request, exc: Exception):
    # El detalle queda en la consola del servidor; al cliente no se le muestra el stack trace.
    log.exception("Error inesperado", exc_info=exc)
    return _error(500, "ERROR_INTERNO", "Ocurrió un error inesperado en el servicio de inventario.")


app.include_router(productos.router)
app.include_router(ventas.router)
app.include_router(proveedores.router)
