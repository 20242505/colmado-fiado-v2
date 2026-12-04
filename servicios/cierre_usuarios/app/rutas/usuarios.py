# Responsable: Pedro Eusebio. Endpoints de login y gestión de usuarios.
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.datos import get_db
from app.servicios import servicio_usuarios

router = APIRouter(tags=["Usuarios y login"])

Rol = Literal["dueno", "empleado"]


class LoginDto(BaseModel):
    nombre_usuario: str = Field(min_length=1, max_length=50)
    clave: str = Field(min_length=1, max_length=200)


class CrearUsuarioDto(BaseModel):
    id_usuario: int = Field(description="Quién hace el cambio (debe ser dueño)")
    nombre: str = Field(min_length=1, max_length=100)
    nombre_usuario: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    clave: str = Field(min_length=6, max_length=200)
    rol: Rol


class EditarUsuarioDto(BaseModel):
    id_usuario: int = Field(description="Quién hace el cambio (debe ser dueño)")
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    nombre_usuario: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    rol: Rol | None = None
    activo: bool | None = None
    clave: str | None = Field(default=None, min_length=6, max_length=200, description="Vacío = no cambia")


@router.post("/auth/login")
def iniciar_sesion(datos: LoginDto, db: Session = Depends(get_db)):
    return servicio_usuarios.iniciar_sesion(db, datos.nombre_usuario, datos.clave)


@router.get("/usuarios")
def listar_usuarios(db: Session = Depends(get_db)):
    return servicio_usuarios.listar_usuarios(db)


@router.post("/usuarios", status_code=201)
def crear_usuario(datos: CrearUsuarioDto, db: Session = Depends(get_db)):
    return servicio_usuarios.crear_usuario(db, datos.id_usuario, datos.nombre, datos.nombre_usuario,
                                           datos.clave, datos.rol)


@router.put("/usuarios/{id_usuario}")
def editar_usuario(id_usuario: int, datos: EditarUsuarioDto, db: Session = Depends(get_db)):
    return servicio_usuarios.editar_usuario(db, datos.id_usuario, id_usuario, datos.nombre,
                                            datos.nombre_usuario, datos.rol, datos.activo, datos.clave)
