from decimal import Decimal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import UsuarioActual, dueno_actual, usuario_actual, validar_credenciales
from backend.datos import get_db
from backend.servicios import servicio_fiado as servicio
from backend.servicios.excepciones import ErrorNegocio
from backend.servicios.catalogo import DatosLinea
from backend.servicios.idempotencia import ClaveOperacion, ejecutar

router = APIRouter(tags=["Clientes y crédito"])


class DatosCliente(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    cedula: str | None = Field(default=None, pattern=r"^\d{3}-\d{7}-\d$")
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)


class EditarCliente(DatosCliente):
    activo: bool | None = None


class Limite(BaseModel):
    nuevo_limite: Decimal = Field(alias="nuevoLimite", ge=0, max_digits=12, decimal_places=2)


class LineaVenta(DatosLinea):
    producto_id: int = Field(alias="idProducto", gt=0)


class CredencialesDueno(BaseModel):
    nombre_usuario: str = Field(min_length=1, max_length=50)
    clave: str = Field(min_length=1, max_length=200)


class VentaFiada(BaseModel):
    id_cliente: int = Field(alias="idCliente", gt=0)
    productos: list[LineaVenta] = Field(min_length=1, max_length=200)
    autorizar_como_dueno: bool = Field(default=False, alias="autorizarComoDueno")
    autorizacion: CredencialesDueno | None = None
    nota: str | None = Field(default=None, max_length=250)


class Abono(BaseModel):
    id_cliente: int = Field(alias="idCliente", gt=0)
    monto: Decimal = Field(max_digits=12)
    nota: str | None = Field(default=None, max_length=250)


@router.get("/clientes")
def clientes(buscar: str | None = None, db: Session = Depends(get_db)):
    return servicio.listar_clientes(db, buscar)


@router.get("/clientes/atrasados")
def clientes_atrasados(db: Session = Depends(get_db)):
    return servicio.atrasados(db)


@router.post("/clientes", status_code=201)
def crear_cliente(datos: DatosCliente, db: Session = Depends(get_db)):
    return servicio.guardar_cliente(db, datos.model_dump())


@router.get("/clientes/{cliente_id}")
def obtener_cliente(cliente_id: int, db: Session = Depends(get_db)):
    cliente = servicio.buscar_cliente(db, cliente_id)
    return servicio.cliente_dict(cliente, servicio.saldo_cliente(db, cliente_id))


@router.put("/clientes/{cliente_id}")
def actualizar_cliente(cliente_id: int, datos: EditarCliente, db: Session = Depends(get_db)):
    return servicio.guardar_cliente(db, datos.model_dump(), cliente_id)


@router.put("/clientes/{cliente_id}/limite", dependencies=[Depends(dueno_actual)])
def definir_limite(cliente_id: int, datos: Limite, db: Session = Depends(get_db)):
    return servicio.cambiar_limite(db, cliente_id, datos.nuevo_limite)


@router.get("/clientes/{cliente_id}/estado-cuenta")
def estado_cuenta(cliente_id: int, db: Session = Depends(get_db)):
    return servicio.estado_cuenta(db, cliente_id)


@router.post("/fiado/ventas", status_code=201, include_in_schema=False)
@router.post("/ventas/credito", status_code=201)
def fiar(datos: VentaFiada, request: Request, db: Session = Depends(get_db),
         vendedor: UsuarioActual = Depends(usuario_actual), clave: ClaveOperacion = None):
    autorizador = None
    if datos.autorizacion:
        credenciales = datos.autorizacion
        perfil = validar_credenciales(db, request, credenciales.nombre_usuario, credenciales.clave)
        if perfil["rol"] != "dueno":
            raise ErrorNegocio("Solo un dueño puede autorizar exceder el límite.", "AUTORIZACION_INVALIDA", 403)
        autorizador = perfil["id_usuario"]
    elif datos.autorizar_como_dueno:
        autorizador = dueno_actual(vendedor).id_usuario
    huella = datos.model_dump(mode="json", exclude={"autorizacion"})
    huella["autorizador"] = autorizador
    return ejecutar(db, vendedor, "venta_credito", clave, huella,
                    lambda: servicio.registrar_venta(db, datos.id_cliente, vendedor, datos.productos, datos.nota, autorizador))


@router.post("/fiado/abonos", status_code=201, include_in_schema=False)
@router.post("/abonos", status_code=201)
def abonar(datos: Abono, db: Session = Depends(get_db), cajero: UsuarioActual = Depends(usuario_actual),
           clave: ClaveOperacion = None):
    return ejecutar(db, cajero, "abono", clave, datos.model_dump(mode="json"),
                    lambda: servicio.registrar_abono(db, datos.id_cliente, cajero.id_usuario, datos.monto, datos.nota))


@router.get("/fiado/saldo-en-la-calle", dependencies=[Depends(dueno_actual)], include_in_schema=False)
@router.get("/creditos/saldo-pendiente", dependencies=[Depends(dueno_actual)])
def saldo_calle(db: Session = Depends(get_db)):
    return servicio.saldo_en_la_calle(db)
