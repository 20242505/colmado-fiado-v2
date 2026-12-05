import logging
import os
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, TimeoutError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from backend.auth import caja_actual, dueno_actual, usuario_actual, verificar_origen
from backend.datos import get_db
from backend.rutas import delivery, cierres, fiado, finanzas, negocio, productos, proveedores, reportes, usuarios, ventas
from backend.servicios.excepciones import ErrorNegocio

app = FastAPI(title="Administrador de Colmado", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
api = APIRouter(prefix="/api", dependencies=[Depends(verificar_origen)])
log = logging.getLogger("colmado")


@api.get("/salud")
def salud(db: Session = Depends(get_db)):
    db.execute(text("select clave from colmado.configuracion limit 1"))
    return {"estado": "ok"}


def error(estado, codigo, mensaje):
    return JSONResponse(
        status_code=estado, content={"codigo": codigo, "mensaje": mensaje},
        headers={"Cache-Control": "no-store"},
    )


@app.middleware("http")
async def sin_cache_para_datos(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(ErrorNegocio)
async def error_negocio(_request: Request, exc: ErrorNegocio):
    return error(exc.estado, exc.codigo, exc.mensaje)


@app.exception_handler(IntegrityError)
async def error_integridad(_request: Request, exc: IntegrityError):
    estado = getattr(exc.orig, "sqlstate", None)
    restriccion = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
    if estado == "23505":
        if "cierres_diarios" in restriccion:
            return error(409, "DIA_CERRADO", "Ese día ya está cerrado.")
        if restriccion == "ux_clientes_cedula":
            return error(409, "DATOS_INVALIDOS", "Ya existe un cliente con esa cédula.")
        return error(409, "DUPLICADO", "Ya existe un registro con ese nombre o código.")
    if estado == "23503":
        return error(400, "REFERENCIA_INVALIDA", "El registro relacionado no existe o está en uso.")
    return error(400, "DATOS_INVALIDOS", "Los datos no cumplen las reglas de la base de datos.")


@app.exception_handler(RequestValidationError)
async def error_validacion(_request: Request, exc: RequestValidationError):
    primero = exc.errors()[0]
    campo = ".".join(str(p) for p in primero["loc"] if p not in ("body", "query"))
    return error(422, "DATOS_INVALIDOS", f"{campo}: {primero['msg']}" if campo else primero["msg"])


@app.exception_handler(HTTPException)
async def error_http(_request: Request, exc: HTTPException):
    codigo = "NO_ENCONTRADO" if exc.status_code == 404 else "ERROR_HTTP"
    return error(exc.status_code, codigo, str(exc.detail))


@app.exception_handler(OperationalError)
@app.exception_handler(TimeoutError)
async def error_conexion(_request: Request, exc: Exception):
    log.warning("Operación de base de datos no disponible (%s).", type(exc).__name__)
    return error(503, "BASE_NO_DISPONIBLE", "La base de datos no respondió. Verifica el estado antes de volver a intentar.")


@app.exception_handler(Exception)
async def error_inesperado(_request: Request, exc: Exception):
    log.error("Error inesperado de la API (%s).", type(exc).__name__)
    return error(500, "ERROR_INTERNO", "Ocurrió un error inesperado.")


api.include_router(usuarios.router)
api.include_router(cierres.router, dependencies=[Depends(dueno_actual)])
api.include_router(fiado.router, dependencies=[Depends(caja_actual)])
api.include_router(productos.router, dependencies=[Depends(usuario_actual)])
api.include_router(proveedores.router, dependencies=[Depends(dueno_actual)])
api.include_router(ventas.router, dependencies=[Depends(caja_actual)])
api.include_router(negocio.router, dependencies=[Depends(dueno_actual)])
api.include_router(finanzas.router)
api.include_router(reportes.router)
api.include_router(delivery.router)
app.include_router(api)


@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse("/login.html")


if not os.getenv("VERCEL"):
    app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent / "public"), name="web")
