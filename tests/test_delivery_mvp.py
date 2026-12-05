import pytest
from fastapi.testclient import TestClient
from app import app
from backend.rutas.delivery import ESTADOS, validar_transicion, Pedido
from backend.servicios.excepciones import ErrorNegocio

@pytest.mark.parametrize("anterior,nuevo", [(a,b) for a, destinos in ESTADOS.items() for b in destinos])
def test_transiciones_permitidas(anterior,nuevo):
    validar_transicion(anterior,nuevo,"Motivo de prueba")

@pytest.mark.parametrize("anterior,nuevo", [("pendiente","entregado"),("listo","en_ruta"),("en_ruta","cancelado"),("entregado","pendiente"),("fallido","listo"),("cancelado","asignado")])
def test_transiciones_invalidas(anterior,nuevo):
    with pytest.raises(ErrorNegocio) as e: validar_transicion(anterior,nuevo,"Motivo")
    assert e.value.estado==409

@pytest.mark.parametrize("anterior,nuevo",[("pendiente","cancelado"),("en_ruta","fallido")])
def test_motivo_obligatorio(anterior,nuevo):
    with pytest.raises(ErrorNegocio) as e: validar_transicion(anterior,nuevo,"  ")
    assert e.value.estado==422

def test_endpoint_y_pantallas():
    paths=app.openapi()["paths"]
    assert "/api/delivery/pedidos" in paths
    assert "/api/delivery/pedidos/{id}/estado" in paths
    assert "/api/ventas/contado" in paths
    with TestClient(app) as c:
        for path in ("/venta_caja.html","/delivery.html","/tracking.html"):
            assert c.get(path).status_code==200
        assert "Venta en local" in c.get("/venta_caja.html").text
        assert "Modo demostración" in c.get("/delivery.html").text
