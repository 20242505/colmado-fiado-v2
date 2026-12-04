import argparse
import re
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.datos import motor
from backend.modelos import Rol, Usuario
from backend.servicios.servicio_usuarios import hashear_clave


def crear_primer_dueno(db: Session, usuario: str, nombre: str, clave: str):
    rol = db.scalar(select(Rol).where(Rol.nombre == "dueno").with_for_update())
    if rol is None:
        raise ValueError("Ejecuta primero la migración de Supabase.")
    if db.scalar(select(Usuario.id_usuario).where(Usuario.id_rol == rol.id_rol).limit(1)) is not None:
        raise ValueError("Ya hay un dueño. Crea otros usuarios desde la aplicación.")
    db.add(Usuario(
        nombre=nombre, nombre_usuario=usuario, clave_hash=hashear_clave(clave),
        id_rol=rol.id_rol, activo=True,
    ))
    db.commit()


def main():
    parser = argparse.ArgumentParser(description="Crea el primer dueño del colmado.")
    parser.add_argument("usuario")
    parser.add_argument("nombre")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,50}", args.usuario):
        parser.error("El usuario debe tener de 3 a 50 caracteres válidos.")
    nombre = args.nombre.strip()
    if not 1 <= len(nombre) <= 100:
        parser.error("El nombre debe tener de 1 a 100 caracteres.")
    clave = getpass("Contraseña del dueño: ")
    if not 12 <= len(clave) <= 200 or clave != getpass("Repite la contraseña: "):
        parser.error("La contraseña debe tener de 12 a 200 caracteres y ambas entradas deben coincidir.")
    try:
        with Session(motor()) as db:
            crear_primer_dueno(db, args.usuario, nombre, clave)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print("Dueño creado.")


if __name__ == "__main__":
    main()
