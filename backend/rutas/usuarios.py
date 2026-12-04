# Responsable: Pedro Eusebio. Endpoints de login y gestión de usuarios.
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, abrir_sesion, cerrar_sesion, dueno_actual, usuario_actual, validar_credenciales
from backend.datos import get_db
from backend.modelos import Usuario
from backend.servicios import servicio_usuarios

router = APIRouter(tags=["Usuarios y login"])

Rol = Literal["dueno", "empleado", "inventario"]


class LoginDto(BaseModel):
    nombre_usuario: str = Field(min_length=1, max_length=50)
    clave: str = Field(min_length=1, max_length=200)


class CrearUsuarioDto(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    nombre_usuario: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    clave: str = Field(min_length=6, max_length=200)
    rol: Rol


class EditarUsuarioDto(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    nombre_usuario: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    rol: Rol | None = None
    activo: bool | None = None
    clave: str | None = Field(default=None, min_length=6, max_length=200, description="Vacío = no cambia")


@router.post("/auth/login")
def iniciar_sesion(datos: LoginDto, request: Request, response: Response, db: Session = Depends(get_db)):
    perfil = validar_credenciales(db, request, datos.nombre_usuario, datos.clave)
    cerrar_sesion(db, request, response)
    abrir_sesion(db, perfil["id_usuario"], request, response)
    return perfil


@router.post("/auth/logout", status_code=204)
def salir(request: Request, response: Response, db: Session = Depends(get_db)):
    cerrar_sesion(db, request, response)


@router.get("/auth/perfil")
def perfil(actual: UsuarioActual = Depends(usuario_actual), db: Session = Depends(get_db)):
    return servicio_usuarios.a_dict(db.get(Usuario, actual.id_usuario), actual.rol)


@router.get("/usuarios", dependencies=[Depends(dueno_actual)])
def listar_usuarios(db: Session = Depends(get_db)):
    return servicio_usuarios.listar_usuarios(db)


@router.post("/usuarios", status_code=201)
def crear_usuario(datos: CrearUsuarioDto, db: Session = Depends(get_db), dueno: UsuarioActual = Depends(dueno_actual)):
    return servicio_usuarios.crear_usuario(db, dueno.id_usuario, datos.nombre, datos.nombre_usuario,
                                           datos.clave, datos.rol)


@router.put("/usuarios/{id_usuario}")
def editar_usuario(id_usuario: int, datos: EditarUsuarioDto, db: Session = Depends(get_db),
                   dueno: UsuarioActual = Depends(dueno_actual)):
    return servicio_usuarios.editar_usuario(db, dueno.id_usuario, id_usuario, datos.nombre,
                                            datos.nombre_usuario, datos.rol, datos.activo, datos.clave)
