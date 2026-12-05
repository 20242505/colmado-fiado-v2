"""MVP de pedidos: cotización y despacho, sin efectos en caja ni existencias."""
from datetime import datetime, timezone
from decimal import Decimal
from secrets import token_urlsafe
from typing import Literal, Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, caja_actual, dueno_actual
from backend.datos import get_db
from backend.modelos import Cliente
from backend.rutas.ventas import DetalleVentaItem
from backend.servicios.servicio_ventas import preparar_detalle
from backend.servicios.idempotencia import ClaveOperacion, ejecutar
from backend.servicios.excepciones import ErrorNegocio, NoEncontradoError
from backend.servicios.precision import dinero
import json

router = APIRouter(prefix="/delivery", tags=["Delivery MVP"])
ESTADOS = {
    "pendiente": {"preparacion", "cancelado"},
    "preparacion": {"listo", "cancelado"},
    "listo": {"asignado", "cancelado"},
    "asignado": {"en_ruta", "cancelado"},
    "en_ruta": {"entregado", "fallido"},
    "entregado": set(), "cancelado": set(), "fallido": set(),
}
Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Telefono = Annotated[str, StringConstraints(strip_whitespace=True, min_length=7, max_length=20)]
Tarifa = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class Pedido(BaseModel):
    cliente_id: int = Field(gt=0)
    zona_id: int = Field(gt=0)
    telefono: Telefono
    direccion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=200)]
    referencia: str | None = Field(default=None, max_length=200)
    notas: str | None = Field(default=None, max_length=250)
    pago: Literal["contra_entrega", "fiado", "tarjeta", "transferencia"]
    tarifa: Tarifa | None = None
    items: list[DetalleVentaItem] = Field(min_length=1, max_length=200)


class Estado(BaseModel):
    estado: Literal["preparacion", "listo", "asignado", "en_ruta", "entregado", "cancelado", "fallido"]
    repartidor_id: int | None = Field(default=None, gt=0)
    motivo: str | None = Field(default=None, max_length=250)


class Prioridad(BaseModel):
    urgente: bool


class Zona(BaseModel):
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    tarifa: Tarifa
    activo: bool = True


class Repartidor(BaseModel):
    nombre: Nombre
    telefono: Telefono
    vehiculo: Literal["moto", "carro"]
    activo: bool = True


def filas(db, sql, **params):
    return [dict(r) for r in db.execute(text(sql), params).mappings()]


def uno(db, sql, **params):
    r = db.execute(text(sql), params).mappings().one_or_none()
    if r is None:
        raise NoEncontradoError("Registro de delivery no encontrado.")
    return dict(r)


def validar_transicion(anterior, nuevo, motivo=None):
    if nuevo not in ESTADOS[anterior]:
        raise ErrorNegocio("Transición de estado inválida.", "ESTADO_INVALIDO", 409)
    if nuevo in {"fallido", "cancelado"} and not (motivo or "").strip():
        raise ErrorNegocio("Indica el motivo.", "MOTIVO_REQUERIDO", 422)


def evento(db, actor, pedido, anterior, nuevo, motivo=None):
    db.execute(text("""INSERT INTO colmado.delivery_eventos
        (negocio_id,delivery_id,usuario_id,anterior,nuevo,motivo)
        VALUES (:n,:id,:u,:anterior,:nuevo,:motivo)"""),
        dict(n=actor.negocio_id, id=pedido, u=actor.id_usuario, anterior=anterior, nuevo=nuevo, motivo=motivo))


@router.post("/pedidos", status_code=201)
def crear(datos: Pedido, actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db),
          clave: ClaveOperacion = None):
    def guardar():
        cliente = db.get(Cliente, datos.cliente_id)
        if cliente is None or not cliente.activo:
            raise NoEncontradoError("Selecciona un cliente activo.")
        zona = uno(db, "SELECT tarifa FROM colmado.delivery_zones WHERE negocio_id=:n AND id=:id AND activo",
                   n=actor.negocio_id, id=datos.zona_id)
        tarifa = zona["tarifa"]
        if datos.tarifa is not None and datos.tarifa != tarifa:
            if actor.rol != "dueno":
                raise ErrorNegocio("Solo el dueño puede cambiar la tarifa.", "PERMISO_DENEGADO", 403)
            tarifa = datos.tarifa
        # Reutiliza validación de precios, stock disponible, unidades y peso del POS.
        # No registra venta ni consume existencias: es una cotización operativa.
        lineas = preparar_detalle(db, actor, datos.items)
        subtotal = dinero(sum((s.subtotal for _, _, s in lineas), Decimal(0)))
        pedido = uno(db, """INSERT INTO colmado.deliveries
            (negocio_id,usuario_id,cliente_id,zona_id,telefono,direccion,referencia,notas,pago,subtotal,tarifa,token)
            VALUES (:n,:u,:c,:z,:tel,:dir,:ref,:notas,:pago,:sub,:tarifa,:token) RETURNING id,token,subtotal,tarifa,estado""",
            n=actor.negocio_id,u=actor.id_usuario,c=datos.cliente_id,z=datos.zona_id,tel=datos.telefono,
            dir=datos.direccion,ref=datos.referencia,notas=datos.notas,pago=datos.pago,sub=subtotal,
            tarifa=tarifa,token=token_urlsafe(32))
        for p,item,s in lineas:
            db.execute(text("""INSERT INTO colmado.delivery_items
                (negocio_id,delivery_id,producto_id,nombre,cantidad,unidad,subtotal,pesaje,requiere_peso)
                VALUES (:n,:id,:p,:nombre,:cant,:unidad,:sub,CAST(:peso AS jsonb),:requiere)"""),
                dict(n=actor.negocio_id,id=pedido["id"],p=p.id_producto,nombre=p.nombre,cant=s.comercial,
                     unidad=s.unidad,sub=s.subtotal,peso=json.dumps(item.pesaje.model_dump(mode="json")) if item.pesaje else None,
                     requiere=p.modalidad=="peso"))
        evento(db, actor, pedido["id"], None, "pendiente")
        return {**pedido, "total": subtotal+tarifa}
    return ejecutar(db, actor, "delivery_mvp", clave, datos.model_dump(mode="json"), guardar)


@router.get("/pedidos")
def cola(actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db)):
    pedidos = filas(db, """SELECT d.*,c.nombre AS cliente,z.nombre AS zona,r.nombre AS repartidor
        FROM colmado.deliveries d JOIN colmado.clientes c ON c.id_cliente=d.cliente_id
        JOIN colmado.delivery_zones z ON z.id=d.zona_id
        LEFT JOIN colmado.delivery_repartidores r ON r.id=d.repartidor_id
        WHERE d.negocio_id=:n ORDER BY
        (d.estado IN ('entregado','cancelado','fallido')), d.urgente DESC,
        d.creado ASC,d.id ASC LIMIT 200""", n=actor.negocio_id)
    ahora = datetime.now(timezone.utc)
    for p in pedidos:
        p["total"] = p["subtotal"] + p["tarifa"]
        p["minutos"] = int((ahora-p["creado"]).total_seconds()/60)
        p["atrasado"] = (p["estado"]=="pendiente" and p["minutos"]>=15) or (
            p["estado"] not in {"entregado","cancelado","fallido"} and p["minutos"]>=45)
    return {"data": pedidos}


@router.get("/pedidos/{id}")
def detalle(id: int, actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db)):
    pedido = uno(db, "SELECT * FROM colmado.deliveries WHERE negocio_id=:n AND id=:id", n=actor.negocio_id,id=id)
    pedido["items"] = filas(db, "SELECT nombre,cantidad,unidad,subtotal,pesaje FROM colmado.delivery_items WHERE negocio_id=:n AND delivery_id=:id ORDER BY id", n=actor.negocio_id,id=id)
    pedido["eventos"] = filas(db, "SELECT anterior,nuevo,fecha,motivo FROM colmado.delivery_eventos WHERE negocio_id=:n AND delivery_id=:id ORDER BY id", n=actor.negocio_id,id=id)
    return pedido


@router.patch("/pedidos/{id}/estado")
def cambiar(id: int, datos: Estado, actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db)):
    p = uno(db, "SELECT * FROM colmado.deliveries WHERE negocio_id=:n AND id=:id FOR UPDATE", n=actor.negocio_id,id=id)
    validar_transicion(p["estado"], datos.estado, datos.motivo)
    repartidor = p["repartidor_id"]
    if datos.estado=="asignado":
        if not datos.repartidor_id:
            raise ErrorNegocio("Selecciona un repartidor.")
        uno(db,"SELECT id FROM colmado.delivery_repartidores WHERE negocio_id=:n AND id=:id AND activo",
            n=actor.negocio_id,id=datos.repartidor_id)
        repartidor = datos.repartidor_id
    if datos.estado=="listo" and db.scalar(text("""SELECT EXISTS(SELECT 1 FROM colmado.delivery_items
            WHERE negocio_id=:n AND delivery_id=:id AND requiere_peso AND pesaje IS NULL)"""),
            dict(n=actor.negocio_id,id=id)):
        raise ErrorNegocio("Hay productos sin pesar.", "PESO_REQUERIDO", 409)
    db.execute(text("""UPDATE colmado.deliveries SET estado=:e,repartidor_id=:r,actualizado=now()
                WHERE negocio_id=:n AND id=:id"""),dict(e=datos.estado,r=repartidor,n=actor.negocio_id,id=id))
    evento(db,actor,id,p["estado"],datos.estado,datos.motivo)
    db.commit()
    return {"id":id,"estado":datos.estado}


@router.patch("/pedidos/{id}/prioridad")
def prioridad(id: int, datos: Prioridad, actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db)):
    p=uno(db,"UPDATE colmado.deliveries SET urgente=:u WHERE negocio_id=:n AND id=:id RETURNING id,urgente",
          u=datos.urgente,n=actor.negocio_id,id=id)
    db.commit()
    return p


@router.get("/zonas")
def zonas(actor: UsuarioActual = Depends(caja_actual), db: Session = Depends(get_db)):
    return {"data":filas(db,"SELECT id,nombre,tarifa,activo FROM colmado.delivery_zones WHERE negocio_id=:n ORDER BY nombre",n=actor.negocio_id)}


@router.post("/zonas",status_code=201)
def zona(datos: Zona, actor: UsuarioActual = Depends(dueno_actual), db: Session = Depends(get_db)):
    r=uno(db,"INSERT INTO colmado.delivery_zones (negocio_id,nombre,tarifa,activo) VALUES (:n,:nombre,:tarifa,:activo) RETURNING id",n=actor.negocio_id,**datos.model_dump())
    db.commit()
    return r


@router.put("/zonas/{id}")
def editar_zona(id:int, datos:Zona, actor:UsuarioActual=Depends(dueno_actual),db:Session=Depends(get_db)):
    r=uno(db,"UPDATE colmado.delivery_zones SET nombre=:nombre,tarifa=:tarifa,activo=:activo WHERE negocio_id=:n AND id=:id RETURNING id",n=actor.negocio_id,id=id,**datos.model_dump())
    db.commit()
    return r


@router.get("/repartidores")
def repartidores(actor: UsuarioActual=Depends(caja_actual), db:Session=Depends(get_db)):
    return {"data":filas(db,"SELECT id,nombre,telefono,vehiculo,activo FROM colmado.delivery_repartidores WHERE negocio_id=:n ORDER BY nombre",n=actor.negocio_id)}


@router.post("/repartidores",status_code=201)
def repartidor(datos:Repartidor,actor:UsuarioActual=Depends(dueno_actual),db:Session=Depends(get_db)):
    r=uno(db,"INSERT INTO colmado.delivery_repartidores (negocio_id,nombre,telefono,vehiculo,activo) VALUES (:n,:nombre,:telefono,:vehiculo,:activo) RETURNING id",n=actor.negocio_id,**datos.model_dump())
    db.commit()
    return r


@router.put("/repartidores/{id}")
def editar_repartidor(id:int,datos:Repartidor,actor:UsuarioActual=Depends(dueno_actual),db:Session=Depends(get_db)):
    r=uno(db,"UPDATE colmado.delivery_repartidores SET nombre=:nombre,telefono=:telefono,vehiculo=:vehiculo,activo=:activo WHERE negocio_id=:n AND id=:id RETURNING id",n=actor.negocio_id,id=id,**datos.model_dump())
    db.commit()
    return r


@router.get("/tracking/{token}")
def tracking(token:str,db:Session=Depends(get_db)):
    if len(token)!=43:
        raise NoEncontradoError("Pedido no encontrado.")
    p=uno(db,"SELECT id,negocio_id,estado,creado,actualizado FROM colmado.deliveries WHERE token=:token",token=token)
    eventos=filas(db,"SELECT nuevo,fecha FROM colmado.delivery_eventos WHERE negocio_id=:n AND delivery_id=:id ORDER BY id",n=p["negocio_id"],id=p["id"])
    return {"id":p["id"],"estado":p["estado"],"creado":p["creado"],"eventos":eventos}
