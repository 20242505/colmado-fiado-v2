import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from urllib.parse import urlsplit

from fastapi import Depends, Request, Response
from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.datos import get_db
from backend.modelos import IntentoLogin, Rol, Sesion, Usuario
from backend.servicios.excepciones import ErrorNegocio
from backend.servicios.servicio_usuarios import iniciar_sesion

COOKIENAME = "colmado_sesion"
DURACION = timedelta(hours=8)
VENTANA_INTENTOS = timedelta(minutes=10)
MAX_INTENTOS = 12


@dataclass(frozen=True)
class UsuarioActual:
    id_usuario: int
    rol: str
    negocio_id: int


def _hash(valor: str) -> str:
    return sha256(valor.encode()).hexdigest()


def verificar_origen(request: Request):
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    origen = request.headers.get("origin")
    if request.headers.get("sec-fetch-site") == "cross-site" or (
        origen and urlsplit(origen).netloc != request.url.netloc
    ):
        raise ErrorNegocio("La solicitud debe venir de la aplicación.", "ORIGEN_INVALIDO", 403)


def _cookie_segura(request: Request) -> bool:
    return bool(os.getenv("VERCEL")) or request.url.scheme == "https"


def validar_credenciales(db: Session, request: Request, usuario: str, clave: str) -> dict:
    # Vercel sobrescribe este encabezado en su proxy. En local se usa la conexión.
    ip = request.headers.get("x-vercel-forwarded-for") if os.getenv("VERCEL") else None
    ip = ip or (request.client.host if request.client else "")
    llave = _hash(f"{ip}:{usuario.strip().lower()}")
    ahora = datetime.now(timezone.utc)
    inicio = insert(IntentoLogin).values(clave=llave, intentos=1, vence_en=ahora + VENTANA_INTENTOS)
    vencido = IntentoLogin.vence_en <= ahora
    reserva = inicio.on_conflict_do_update(
        index_elements=[IntentoLogin.clave],
        set_={
            "intentos": case((vencido, 1), else_=IntentoLogin.intentos + 1),
            "vence_en": case((vencido, inicio.excluded.vence_en), else_=IntentoLogin.vence_en),
        },
        where=vencido | (IntentoLogin.intentos < MAX_INTENTOS),
    ).returning(IntentoLogin.intentos)
    permitido = db.scalar(reserva)
    db.commit()
    if permitido is None:
        raise ErrorNegocio("Demasiados intentos. Espera unos minutos.", "DEMASIADOS_INTENTOS", 429)
    perfil = iniciar_sesion(db, usuario, clave)
    db.execute(delete(IntentoLogin).where(IntentoLogin.clave == llave))
    return perfil


def abrir_sesion(db: Session, usuario: int, request: Request, response: Response):
    ahora = datetime.now(timezone.utc)
    db.execute(delete(Sesion).where(Sesion.vence_en <= ahora))
    db.execute(delete(IntentoLogin).where(IntentoLogin.vence_en <= ahora))
    token = token_urlsafe(32)
    db.add(Sesion(token_hash=_hash(token), id_usuario=usuario, vence_en=ahora + DURACION))
    db.commit()
    response.set_cookie(COOKIENAME, token, httponly=True, secure=_cookie_segura(request), samesite="strict")


def cerrar_sesion(db: Session, request: Request, response: Response):
    token = request.cookies.get(COOKIENAME)
    if token:
        db.execute(delete(Sesion).where(Sesion.token_hash == _hash(token)))
        db.commit()
    response.delete_cookie(COOKIENAME, httponly=True, secure=_cookie_segura(request), samesite="strict")


def usuario_actual(request: Request, db: Session = Depends(get_db)) -> UsuarioActual:
    token = request.cookies.get(COOKIENAME)
    if token:
        fila = db.execute(
            select(Usuario.id_usuario, Rol.nombre, Usuario.negocio_id)
            .join(Sesion, Sesion.id_usuario == Usuario.id_usuario)
            .join(Rol, Rol.id_rol == Usuario.id_rol)
            .where(Sesion.token_hash == _hash(token), Sesion.vence_en > func.now(), Usuario.activo)
        ).one_or_none()
        if fila:
            return UsuarioActual(fila.id_usuario, fila.nombre, fila.negocio_id)
    raise ErrorNegocio("Inicia sesión para continuar.", "SESION_REQUERIDA", 401)


def dueno_actual(usuario: UsuarioActual = Depends(usuario_actual)) -> UsuarioActual:
    if usuario.rol != "dueno":
        raise ErrorNegocio("Esta operación requiere un dueño activo.", "PERMISO_DENEGADO", 403)
    return usuario


def caja_actual(usuario: UsuarioActual = Depends(usuario_actual)) -> UsuarioActual:
    if usuario.rol not in {"dueno", "empleado"}:
        raise ErrorNegocio("Esta operación requiere acceso a Caja.", "PERMISO_DENEGADO", 403)
    return usuario


def inventario_actual(usuario: UsuarioActual = Depends(usuario_actual)) -> UsuarioActual:
    if usuario.rol not in {"dueno", "inventario"}:
        raise ErrorNegocio("Esta operación requiere acceso a Inventario.", "PERMISO_DENEGADO", 403)
    return usuario
