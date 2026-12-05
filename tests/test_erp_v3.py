"""Pruebas locales de catálogo, pesaje y transacciones del ERP V3."""
import hashlib
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import BytesIO
from threading import Barrier
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from PIL import Image
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import app
from backend.crear_dueno import crear_primer_dueno
from backend.datos import get_db, motor
from backend.modelos import (
    AsientoContable, DetalleAsiento, DetalleVenta, HistorialEtiqueta, MedicionPeso, MovimientoInventario, Usuario,
)
from backend.servicios import precision
from backend.servicios.jornada import hoy_rd


def test_redondeo_comercial():
    assert precision.dinero(Decimal("2.005")) == Decimal("2.01")
    assert precision.cantidad(Decimal("0.0000005")) == Decimal("0.000001")


@pytest.fixture(scope="module")
def dueno_v3():
    url = os.getenv("COLMADO_V3_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Configura COLMADO_V3_TEST_DATABASE_URL con una base desechable migrada.")
    with pytest.MonkeyPatch.context() as entorno:
        entorno.setenv("COLMADO_DATABASE_URL", url)
        motor.cache_clear()
        clave = secrets.token_urlsafe(20)
        with Session(motor()) as db:
            crear_primer_dueno(db, "dueno_v3", "Dueño de prueba", clave)
        with TestClient(app) as cliente:
            login = cliente.post("/api/auth/login", json={"nombre_usuario": "dueno_v3", "clave": clave})
            assert login.status_code == 200, login.text
            yield cliente
        motor().dispose()
        motor.cache_clear()


def test_catalogo_pesaje_y_reintentos(dueno_v3):
    api = dueno_v3
    categoria = api.post("/api/productos/categorias", json={"nombre": "Pruebas V3"}).json()["id_categoria"]
    base = {"categoria_id": categoria, "precio_compra": "100", "precio_venta": "180", "stock": "1"}
    queso = api.post("/api/productos", json=base | {
        "codigo": "QUESO-SINT", "nombre": "Queso de prueba", "modalidad": "peso",
        "unidad_base": "lb", "unidad_venta": "lb", "stock": "3",
    })
    assert queso.status_code == 201, queso.text
    producto = queso.json()["id_producto"]
    ruta = f"/api/productos/{producto}"
    codigo = api.get(f"{ruta}/codigos").json()["data"][0]["codigo"]
    resuelto = api.get("/api/productos/buscar-codigo", params={"codigo": codigo})
    assert resuelto.json()["producto"]["id_producto"] == producto

    proveedor = api.post("/api/proveedores", json={"nombre": "Proveedor sintético"}).json()["id_proveedor"]
    compra = api.post(f"/api/proveedores/{proveedor}/compras", json={
        "items": [{"producto_id": producto, "cantidad": "453.592370", "unidad": "g", "costo_unitario": "1"}],
    })
    assert compra.status_code == 201, compra.text
    assert api.get(ruta).json()["existencia_exacta"] == "4.000000"
    assert api.get(ruta).json()["costo_promedio"] == "188.398093"

    cotizar = f"{ruta}/cotizar"
    venta = "/api/ventas/contado"
    linea = {"producto_id": producto, "cantidad": "1.25", "codigo_escaneado": codigo}
    assert api.post(cotizar, json=linea).json()["codigo"] == "PESO_REQUERIDO"
    assert api.post(venta, json={"items": [linea]}).json()["codigo"] == "PESO_REQUERIDO"
    assert api.post(cotizar, json=linea | {"cantidad": "0"}).status_code == 422
    medida = {"neto": "1.25", "unidad": "lb", "fuente": "manual"}
    linea |= {"pesaje": medida}
    cotizacion = api.post(cotizar, json=linea)
    assert cotizacion.status_code == 200, cotizacion.text
    assert cotizacion.json()["subtotal"] == "225.00"
    assert api.post(cotizar, json=linea | {"pesaje": medida | {"neto": "1.01"}}).json()["codigo"] == "PESO_REQUERIDO"
    assert api.post(cotizar, json=linea | {"pesaje": medida | {"bruto": "1.5", "tara": "0.5"}}).status_code == 422
    linea |= {"pesaje": medida | {"bruto": "1.5", "tara": "0.25"}}

    # Use conexiones independientes para comprobar solicitudes simultáneas.
    engine = motor()
    concurrente = create_engine(engine.url, execution_options=engine.get_execution_options(), pool_size=4)

    def conexion():
        with Session(concurrente, expire_on_commit=False) as db:
            yield db

    previo = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = conexion
    barrera = Barrier(2, timeout=10)

    def cobrar(clave, esperar=False, item=linea):
        with TestClient(app, cookies=api.cookies) as cajero:
            if esperar:
                barrera.wait()
            return cajero.post(venta, headers={"Idempotency-Key": clave}, json={"items": [item]})

    try:
        with ThreadPoolExecutor(max_workers=2) as trabajadores:
            respuestas = list(trabajadores.map(lambda _: cobrar("venta-v3-concurrente", True), range(2)))
        assert [r.status_code for r in respuestas] == [201, 201], [r.text for r in respuestas]
        assert respuestas[0].json() == respuestas[1].json()
        id_venta = respuestas[0].json()["id_venta"]
        assert respuestas[0].json()["total"] == 225
        conflicto = cobrar("venta-v3-concurrente", item=linea | {"cantidad": "1", "pesaje": medida | {"neto": "1"}})
        assert conflicto.status_code == 409 and conflicto.json()["codigo"] == "IDEMPOTENCIA_CONFLICTO"
        assert api.get(ruta).json()["existencia_exacta"] == "2.750000"

        agotador = linea | {"cantidad": "2", "pesaje": medida | {"neto": "2"}}
        with ThreadPoolExecutor(max_workers=2) as trabajadores:
            resultados = list(trabajadores.map(lambda n: cobrar(f"agotamiento-v3-{n}", True, agotador), range(2)))
        assert sorted(r.status_code for r in resultados) == [201, 409]
        assert api.get(ruta).json()["existencia_exacta"] == "0.750000"
    finally:
        if previo:
            app.dependency_overrides[get_db] = previo
        else:
            app.dependency_overrides.pop(get_db)
        concurrente.dispose()

    paquete = api.post(f"{ruta}/presentaciones", json={"nombre": "Paquete de 2 lb", "cantidad_base": "2"})
    assert paquete.status_code == 201, paquete.text
    alta_codigo = {"codigo": "012345678905", "formato": "upca", "presentacion_id": paquete.json()["id"]}
    invalido = api.post(f"{ruta}/codigos", json=alta_codigo | {"codigo": "012345678906"})
    assert invalido.json()["codigo"] == "CODIGO_INVALIDO"
    assert api.post(f"{ruta}/codigos", json=alta_codigo).status_code == 201
    codigo_leido = api.get("/api/productos/buscar-codigo", params={"codigo": alta_codigo["codigo"]}).json()
    assert codigo_leido["codigo"] == "012345678905"
    assert codigo_leido["presentacion_id"] == paquete.json()["id"]
    equivalencia = api.get("/api/productos/buscar-codigo", params={"codigo": "0012345678905"})
    assert equivalencia.json() == codigo_leido
    duplicado = api.post(f"{ruta}/codigos", json={"codigo": "0012345678905", "formato": "ean13"})
    assert duplicado.status_code == 409

    etiqueta = f"{ruta}/etiquetas"
    png = api.post(etiqueta, json={"codigo": codigo, "formato": "png"})
    pdf = api.post(etiqueta, json={"codigo": "012345678905", "formato": "pdf", "copias": 2})
    svg = api.post(etiqueta, json={"codigo": codigo, "formato": "svg"})
    assert png.status_code == pdf.status_code == svg.status_code == 200, [r.text[:500] for r in (png, pdf, svg) if r.status_code != 200]
    imagen = Image.open(BytesIO(png.content))
    assert imagen.format == "PNG"
    assert pdf.content.startswith(b"%PDF-")
    assert ElementTree.fromstring(svg.content).tag == "{http://www.w3.org/2000/svg}svg"
    with Session(motor()) as db:
        assert db.scalar(select(func.count()).select_from(HistorialEtiqueta)) == 3
        detalle = db.scalar(select(DetalleVenta).where(DetalleVenta.id_venta == id_venta))
        assert detalle.cantidad == Decimal("1.25")
        assert detalle.costo_unitario == Decimal("188.398093")
        leido = db.get(MedicionPeso, detalle.id_detalle_venta)
        assert (leido.neto, leido.unidad, leido.fuente) == (Decimal("1.25"), "lb", "manual")
        assert (leido.bruto, leido.tara, leido.neto_reportado) == (Decimal("1.50"), Decimal("0.25"), False)
        assert db.scalar(select(func.sum(MovimientoInventario.cantidad)).where(
            MovimientoInventario.id_producto == producto,
        )) == Decimal("0.75")


def test_catalogo_importa_csv_y_xlsx(dueno_v3):
    api = dueno_v3
    assert api.post("/api/productos/categorias", json={"nombre": "Importación"}).status_code == 201
    ruta = "/api/productos/importacion"
    cabecera = "codigo,nombre,categoria,precio_compra,precio_venta,stock"
    assert api.get(ruta + "/plantilla").text.startswith("\ufeff" + cabecera)

    def vista(archivo, formato):
        respuesta = api.post(ruta + "/vista-previa", params={"formato": formato}, content=archivo)
        assert respuesta.status_code == 200, respuesta.text[:1000]
        return respuesta.json()

    def confirmar(archivo, huella=None, formato="csv", clave="catalogo-v3-sintetico"):
        return api.post(ruta + "/confirmar",
                        params={"formato": formato, "huella": huella or hashlib.sha256(archivo).hexdigest()},
                        headers={"Idempotency-Key": clave}, content=archivo)

    fallido = (cabecera + "\n0001,Arroz,Importación,0,1,0\n0001,Arroz,Importación,0,1,0").encode()
    reporte = vista(fallido, "csv")
    assert (reporte["validas"], len(reporte["filas"][1]["errores"])) == (1, 2)
    assert confirmar(fallido).status_code == 409
    assert api.get("/api/productos/buscar-codigo", params={"codigo": "0001"}).status_code == 404

    libro = Workbook()
    hoja = libro.active
    hoja.append(cabecera.split(","))
    hoja.append(["0001", "Arroz", "Importación", 0, 1, 2])
    salida = BytesIO()
    libro.save(salida)
    excel = salida.getvalue()
    ver = vista(excel, "xlsx")
    assert ver["validas"] == 1 and ver["filas"][0]["codigo"] == "0001"
    assert confirmar(excel, ver["huella"], "xlsx").json() == {"importados": 1}
    assert api.get("/api/productos/buscar-codigo", params={"codigo": "0001"}).status_code == 200

    masivo = "\n".join([cabecera] + [
        f"XLS-{n:04},Producto de importación {n:04},Importación,1.75,3.50,1" for n in range(2000)
    ]).encode()
    reporte = vista(masivo, "csv")
    assert reporte["validas"] == len(reporte["filas"]) == 2000
    respuesta = confirmar(masivo, "0" * 64, clave="catalogo-v3-masivo")
    assert respuesta.status_code == 409 and respuesta.json()["codigo"] == "ARCHIVO_CAMBIO"
    posterior = confirmar(masivo, reporte["huella"], clave="catalogo-v3-masivo")
    assert posterior.status_code == 201, posterior.text[:1000]
    assert posterior.json() == confirmar(masivo, reporte["huella"], clave="catalogo-v3-masivo").json() == {"importados": 2000}
    ultimo = api.get("/api/productos/buscar-codigo", params={"codigo": "XLS-1999"}).json()["producto"]
    assert ultimo["existencia_exacta"] == "1.000000"


def test_partida_doble_apertura_transferencia_y_deuda(dueno_v3):
    api = dueno_v3
    dia = hoy_rd().isoformat()
    ruta = "/api/finanzas"

    def guardar(path, datos, clave, codigo=201):
        resultado = api.post(ruta + path, json=datos, headers={"Idempotency-Key": "finanzas-" + clave})
        assert resultado.status_code == codigo, resultado.text
        return resultado.json()

    clave_caja = secrets.token_urlsafe(20)
    assert api.post("/api/usuarios", json={"nombre_usuario": "asistente_v3", "nombre": "Caja V3",
                                         "clave": clave_caja, "rol": "empleado"}).status_code == 201
    with TestClient(app) as asistente:
        assert asistente.post("/api/auth/login", json={"nombre_usuario": "asistente_v3", "clave": clave_caja}).status_code == 200
        assert asistente.get(ruta + "/resumen").status_code == 403
    assert api.post(ruta + "/cuentas", json={"fecha_apertura": dia, "clase": "activo",
                                            "codigo": "1", "nombre": "Caja"}).json()["codigo"] == "IDEMPOTENCIA_REQUERIDA"

    ids = {}
    for codigo, nombre, clase, tipo, limite in (
        ("101", "Caja", "activo", "caja", None), ("102", "Banco", "activo", "banco", None),
        ("201", "Tarjeta", "pasivo", "tarjeta", "1000"), ("301", "Capital inicial", "patrimonio", None, None),
        ("601", "Comisión", "gasto", None, None),
    ):
        cuenta = guardar("/cuentas", {"fecha_apertura": dia, "clase": clase, "codigo": codigo,
                                      "nombre": nombre, "tipo_financiero": tipo, "limite_credito": limite}, codigo)
        ids[nombre] = cuenta["id"]

    base = {"fecha": dia, "descripcion": "Movimiento de prueba"}
    transferencia = base | {"tipo": "transferencia", "monto": "100",
                            "debito_id": ids["Banco"], "credito_id": ids["Caja"]}
    assert guardar("/movimientos", transferencia, "antes", 409)["codigo"] == "APERTURA_REQUERIDA"
    apertura = base | {"referencia": "Evidencia sintética A1", "partidas": [
        {"cuenta_id": ids["Caja"], "debe": "700"},
        {"cuenta_id": ids["Tarjeta"], "haber": "200"},
        {"cuenta_id": ids["Capital inicial"], "haber": "500"},
    ]}
    invalida = apertura | {"partidas": apertura["partidas"][:2] + [{"cuenta_id": ids["Capital inicial"], "haber": "499"}]}
    assert guardar("/apertura", invalida, "invalida", 400)["codigo"] == "ASIENTO_DESCUADRADO"
    inicial = guardar("/apertura", apertura, "apertura")
    assert inicial == guardar("/apertura", apertura, "apertura")
    resumen = api.get(ruta + "/resumen").json()
    assert resumen["liquidez"] == "700.00"
    assert resumen["obligaciones_financieras"] == "200.00"
    assert next(c for c in resumen["cuentas"] if c["nombre"] == "Tarjeta")["credito_disponible"] == "800.00"

    mover = guardar("/movimientos", transferencia, "transferencia")
    assert mover == guardar("/movimientos", transferencia, "transferencia")
    assert api.get(ruta + "/resumen").json()["liquidez"] == "700.00"
    pago = base | {"tipo": "pago_deuda", "monto": "70", "debito_id": ids["Tarjeta"], "credito_id": ids["Banco"]}
    pagado = guardar("/movimientos", pago, "pago")
    comision = base | {"tipo": "egreso", "monto": "5", "debito_id": ids["Comisión"], "credito_id": ids["Banco"]}
    guardar("/movimientos", comision, "comision")
    resumen = api.get(ruta + "/resumen").json()
    assert (resumen["liquidez"], resumen["obligaciones_financieras"]) == ("625.00", "130.00")
    revertido = guardar(f"/movimientos/{pagado['id']}/revertir", base, "reversion")
    assert revertido["reversion_de"] == pagado["id"]
    assert guardar(f"/movimientos/{pagado['id']}/revertir", base, "otra-reversion", 409)["codigo"] == "YA_REVERTIDO"
    resumen = api.get(ruta + "/resumen").json()
    assert (resumen["liquidez"], resumen["obligaciones_financieras"]) == ("695.00", "200.00")
    filtrar = api.get(ruta + "/movimientos", params={"cuenta_id": ids["Banco"], "limite": 2}).json()
    assert [m["tipo"] for m in filtrar["data"]] == ["reversion", "egreso"]
    assert filtrar["siguiente"] is not None
    for asiento in api.get(ruta + "/movimientos").json()["data"]:
        assert sum(Decimal(p["debe"]) - Decimal(p["haber"]) for p in asiento["partidas"]) == 0

    # La base rechaza asientos desbalanceados y líneas añadidas a un asiento registrado.
    with Session(motor()) as db:
        responsable = db.scalar(select(Usuario).where(Usuario.nombre_usuario == "dueno_v3"))
        directo = AsientoContable(negocio_id=responsable.negocio_id, tipo="transferencia", fecha=hoy_rd(),
                                  usuario_id=responsable.id_usuario, descripcion="Prueba de restricción en PostgreSQL")
        db.add(directo)
        db.flush()
        identificador = directo.id_asiento
        db.add(DetalleAsiento(negocio_id=responsable.negocio_id, asiento_id=identificador,
                              cuenta_id=ids["Caja"], debe=Decimal("1.00"), haber=Decimal("0")))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        assert db.get(AsientoContable, identificador) is None
        db.add(DetalleAsiento(negocio_id=responsable.negocio_id, asiento_id=inicial["id"],
                              cuenta_id=ids["Banco"], debe=Decimal("1.00"), haber=Decimal("0")))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
