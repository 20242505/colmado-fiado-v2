# Responsable: Pedro Eusebio. Login y gestión de usuarios.
# Las claves se guardan con PBKDF2-SHA256 + sal aleatoria (librería estándar de Python, sin dependencias):
# formato "pbkdf2_sha256$iteraciones$sal_hex$hash_hex". Nunca se guarda ni se devuelve la clave en texto.
import hashlib
import hmac
import secrets
from datetime import timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.modelos import Rol, Sesion, Usuario
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError

ITERACIONES = 600_000


def hashear_clave(clave: str) -> str:
    sal = secrets.token_bytes(16)
    resumen = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, ITERACIONES)
    return f"pbkdf2_sha256${ITERACIONES}${sal.hex()}${resumen.hex()}"


def verificar_clave(clave: str, guardado: str) -> bool:
    try:
        algoritmo, iteraciones, sal, esperado = guardado.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        resumen = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), int(iteraciones))
    except (ValueError, OverflowError):
        return False
    return hmac.compare_digest(resumen.hex(), esperado)  # comparación en tiempo constante


def _iso_utc(valor) -> str | None:
    if valor is None:
        return None
    return valor.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def a_dict(usuario: Usuario, rol: str) -> dict:
    return {
        "id_usuario": usuario.id_usuario,
        "nombre": usuario.nombre,
        "nombre_usuario": usuario.nombre_usuario,
        "rol": rol,
        "activo": usuario.activo,
        "fecha_creacion": _iso_utc(usuario.fecha_creacion),
    }


def _id_rol(db: Session, nombre_rol: str) -> int:
    rol = db.query(Rol).filter(Rol.nombre == nombre_rol).one_or_none()
    if rol is None:
        raise ErrorNegocio("El rol debe ser 'dueno' o 'empleado'.")
    return rol.id_rol


def _nombre_rol(db: Session, id_rol: int) -> str:
    return db.get(Rol, id_rol).nombre


def iniciar_sesion(db: Session, nombre_usuario: str, clave: str) -> dict:
    usuario = (db.query(Usuario)
               .filter(func.lower(Usuario.nombre_usuario) == nombre_usuario.strip().lower())
               .one_or_none())
    # Mismo mensaje si no existe o si la clave falla: no se revela qué usuarios existen.
    if usuario is None or not verificar_clave(clave, usuario.clave_hash):
        raise ErrorNegocio("Usuario o contraseña incorrectos.", "CREDENCIALES_INVALIDAS", 401)
    if not usuario.activo:
        raise ErrorNegocio("Este usuario está desactivado. Habla con el dueño.", "USUARIO_INACTIVO", 403)
    return a_dict(usuario, _nombre_rol(db, usuario.id_rol))


def listar_usuarios(db: Session) -> list[dict]:
    filas = (db.query(Usuario, Rol.nombre).join(Rol, Rol.id_rol == Usuario.id_rol)
             .order_by(Usuario.nombre).all())
    return [a_dict(u, rol) for u, rol in filas]


def exigir_dueno(db: Session, id_usuario: int, accion: str = "gestionar usuarios") -> Usuario:
    """Solo un dueño activo puede crear/cambiar usuarios o cerrar el día."""
    usuario = db.get(Usuario, id_usuario)
    if usuario is None or not usuario.activo or _nombre_rol(db, usuario.id_rol) != "dueno":
        raise ErrorNegocio(f"Solo el dueño puede {accion}.", "PERMISO_DENEGADO", 403)
    return usuario


def _hay_otro_dueno_activo(db: Session, excepto_id: int) -> bool:
    return db.query(Usuario).join(Rol, Rol.id_rol == Usuario.id_rol).filter(
        Rol.nombre == "dueno", Usuario.activo == True, Usuario.id_usuario != excepto_id).count() > 0


def crear_usuario(db: Session, id_dueno: int, nombre: str, nombre_usuario: str, clave: str, rol: str) -> dict:
    exigir_dueno(db, id_dueno)
    usuario = Usuario(nombre=nombre.strip(), nombre_usuario=nombre_usuario.strip(),
                      clave_hash=hashear_clave(clave), id_rol=_id_rol(db, rol), activo=True)
    db.add(usuario)
    db.commit()  # nombre_usuario repetido -> IntegrityError -> 409 DUPLICADO (main.py)
    db.refresh(usuario)
    return a_dict(usuario, rol)


def editar_usuario(db: Session, id_dueno: int, id_usuario: int, nombre: str | None, nombre_usuario: str | None,
                   rol: str | None, activo: bool | None, clave: str | None) -> dict:
    # Dos cambios simultáneos no pueden quitar a todos los dueños.
    db.execute(select(Rol.id_rol).where(Rol.nombre == "dueno").with_for_update()).scalar_one()
    exigir_dueno(db, id_dueno)
    usuario = db.get(Usuario, id_usuario)
    if usuario is None:
        raise NoEncontradoError("Usuario no encontrado.")

    rol_actual = _nombre_rol(db, usuario.id_rol)
    deja_de_ser_dueno = rol_actual == "dueno" and usuario.activo and (
        activo is False or (rol is not None and rol != "dueno"))
    if deja_de_ser_dueno and not _hay_otro_dueno_activo(db, usuario.id_usuario):
        raise ErrorNegocio("Debe quedar al menos un dueño activo.", "ULTIMO_DUENO", 409)

    if nombre is not None:
        usuario.nombre = nombre.strip()
    if nombre_usuario is not None:
        usuario.nombre_usuario = nombre_usuario.strip()
    if rol is not None:
        usuario.id_rol = _id_rol(db, rol)
    if activo is not None:
        usuario.activo = activo
    if clave:
        usuario.clave_hash = hashear_clave(clave)
    if clave or activo is False:
        db.execute(delete(Sesion).where(Sesion.id_usuario == id_usuario))
    db.commit()
    db.refresh(usuario)
    return a_dict(usuario, _nombre_rol(db, usuario.id_rol))
