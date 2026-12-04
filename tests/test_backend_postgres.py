"""Prueba de integración. Requiere una base desechable con la migración aplicada."""
import os
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import app
from backend.crear_dueno import crear_primer_dueno
from backend.datos import motor
from backend.modelos import Venta
from backend.servicios.servicio_cierre import hoy_rd


def test_login_muestra_solo_el_acceso_para_el_colmado():
    with TestClient(app) as usuario:
        login = usuario.get("/login.html")
    assert login.status_code == 200
    assert "asignados para este colmado" in login.text
    assert "Usuarios de prueba" not in login.text
    assert "Mi Colmado" in login.text


def test_flujo_del_colmado_con_postgres(monkeypatch):
    url = os.getenv("COLMADO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Configura COLMADO_TEST_DATABASE_URL con una base desechable y vacía.")
    monkeypatch.setenv("COLMADO_DATABASE_URL", url)
    motor.cache_clear()
    clave_dueno = secrets.token_urlsafe(20)
    clave_cajero = secrets.token_urlsafe(20)
    clave_inventario = secrets.token_urlsafe(20)
    with Session(motor()) as db:
        crear_primer_dueno(db, "dueno_test", "Dueño de prueba", clave_dueno)

    with TestClient(app) as dueno, TestClient(app) as cajero, TestClient(app) as inventario:
        assert dueno.get("/", follow_redirects=False).headers["location"] == "/login.html"
        assert dueno.get("/login.html").status_code == 200
        assert dueno.get("/api/salud").json() == {"estado": "ok"}
        assert cajero.get("/api/clientes").status_code == 401
        assert cajero.post("/api/auth/login", json={"nombre_usuario": "dueno_test", "clave": "incorrecta"}).status_code == 401
        login = dueno.post("/api/auth/login", json={"nombre_usuario": "dueno_test", "clave": clave_dueno})
        assert login.status_code == 200, login.text
        assert "httponly" in login.headers["set-cookie"].lower()
        assert login.headers["cache-control"] == "no-store"
        id_dueno = login.json()["id_usuario"]

        nuevo = dueno.post("/api/usuarios", json={
            "nombre_usuario": "cajero_test", "nombre": "Cajero", "clave": clave_cajero, "rol": "empleado",
        })
        assert nuevo.status_code == 201, nuevo.text
        id_cajero = nuevo.json()["id_usuario"]
        assert cajero.post("/api/auth/login", json={
            "nombre_usuario": "cajero_test", "clave": clave_cajero,
        }).status_code == 200
        assert dueno.post("/api/usuarios", json={
            "nombre_usuario": "inventario_test", "nombre": "Inventario", "clave": clave_inventario,
            "rol": "inventario",
        }).status_code == 201
        assert inventario.post("/api/auth/login", json={
            "nombre_usuario": "inventario_test", "clave": clave_inventario,
        }).status_code == 200
        assert inventario.get("/api/auth/perfil").json()["rol"] == "inventario"
        assert inventario.get("/api/clientes").status_code == 403
        assert inventario.get("/api/ventas/historial").status_code == 403
        assert cajero.get("/api/cierres/resumen").status_code == 403
        assert cajero.get("/api/negocio/resumen").status_code == 403

        categoria = dueno.post("/api/productos/categorias", json={"nombre": "Bebidas"}).json()["id_categoria"]
        p = dueno.post("/api/productos", json={
            "codigo": "TEST-001", "categoria_id": categoria, "nombre": "Agua",
            "precio_compra": 15, "precio_venta": 25, "stock": 6, "stock_minimo": 3,
        })
        assert p.status_code == 201, p.text
        producto = p.json()["id_producto"]
        assert "precio_compra" not in cajero.get("/api/productos").json()["data"][0]
        assert inventario.put(f"/api/productos/{producto}", json={
            "codigo": "AGUA-02", "stock": 6, "stock_anterior": 6,
        }).json()["codigo"] == "AGUA-02"
        assert inventario.put(f"/api/productos/{producto}", json={
            "nombre": "No debe guardarse", "stock": 9, "stock_anterior": 1,
        }).status_code == 409
        assert inventario.get(f"/api/productos/{producto}").json()["nombre"] == "Agua"
        assert inventario.delete(f"/api/productos/{producto}").status_code == 403
        assert cajero.post("/api/productos/categorias", json={"nombre": "Manipulación", "id_usuario": id_dueno}).status_code == 403
        assert dueno.post("/api/productos/categorias", json={"nombre": "Origen externo"},
                          headers={"Origin": "https://example.invalid"}).status_code == 403

        cliente = cajero.post("/api/clientes", json={"nombre": "María Pérez"}).json()["idCliente"]
        assert cajero.get("/api/clientes", params={"buscar": "maria"}).json()[0]["idCliente"] == cliente
        url_limite = f"/api/clientes/{cliente}/limite"
        assert cajero.put(url_limite, json={"idUsuario": id_dueno, "nuevoLimite": 25}).status_code == 403
        assert dueno.put(url_limite, json={"nuevoLimite": 25}).status_code == 200

        def fiar(**extra):
            return cajero.post("/api/ventas/credito", json={
                "idCliente": cliente, "productos": [{"idProducto": producto, "cantidad": 1}],
                "idUsuario": id_dueno, **extra,
            })

        primera = fiar()
        assert primera.status_code == 201, primera.text
        assert primera.json()["saldoNuevo"] == 25
        excedida = fiar(idUsuarioAutoriza=id_dueno)
        assert excedida.status_code == 409 and excedida.json()["codigo"] == "LIMITE_EXCEDIDO"
        assert cajero.get(f"/api/productos/{producto}/stock").json()["stock_actual"] == 5
        autorizada = fiar(autorizacion={"nombre_usuario": "dueno_test", "clave": clave_dueno})
        assert autorizada.status_code == 201, autorizada.text
        assert autorizada.json()["autorizadaPor"] == id_dueno
        assert cajero.get("/api/usuarios").status_code == 403

        with Session(motor()) as db:
            venta_id = autorizada.json()["idVenta"]
            assert db.scalar(select(Venta.id_usuario).where(Venta.id_venta == venta_id)) == id_cajero
            db.execute(update(Venta).where(Venta.id_venta.in_([primera.json()["idVenta"], venta_id]))
                       .values(fecha=datetime.now(timezone.utc) - timedelta(days=20)))
            db.commit()
        assert dueno.get("/api/clientes/atrasados").json()["cantidadAtrasados"] == 1
        abono = cajero.post("/api/fiado/abonos", json={"idCliente": cliente, "monto": 10})
        assert abono.json()["saldoNuevo"] == 40
        assert cajero.post("/api/fiado/abonos", json={"idCliente": cliente, "monto": 41}).json()["codigo"] == "ABONO_INVALIDO"
        estado = cajero.get(f"/api/clientes/{cliente}/estado-cuenta").json()
        assert estado["totalFiado"] == 50 and estado["totalAbonado"] == 10
        assert dueno.get("/api/fiado/saldo-en-la-calle").json()["totalEnLaCalle"] == 40

        contado = cajero.post("/api/ventas/contado", json={"items": [{"producto_id": producto, "cantidad": 2}]})
        assert contado.status_code == 201, contado.text
        assert contado.json()["id_usuario"] == id_cajero
        assert cajero.get("/api/ventas/historial").json()["data"][0]["tipo"] == "contado"
        assert inventario.put(f"/api/productos/{producto}", json={"precio_compra": 40}).status_code == 200
        proveedor = dueno.post("/api/proveedores", json={"nombre": "Proveedor"}).json()["id_proveedor"]
        compra = dueno.post(f"/api/proveedores/{proveedor}/compras", json={
            "items": [{"producto_id": producto, "cantidad": 2, "costo_unitario": 15}],
        })
        assert compra.status_code == 201, compra.text
        compra_id = compra.json()["id_compra"]
        pago = dueno.post(f"/api/proveedores/{proveedor}/pagos", json={"compra_id": compra_id, "monto": 30})
        assert pago.status_code == 201, pago.text
        assert dueno.get(f"/api/proveedores/{proveedor}/compras").json()["data"][0]["estado_pago"] == "pagada"
        assert dueno.get(f"/api/productos/{producto}/stock").json()["stock_actual"] == 4

        assert cajero.post("/api/gastos", json={"descripcion": "Gasto de prueba", "monto": 5}).status_code == 403
        assert dueno.post("/api/gastos", json={"descripcion": "Gasto de prueba", "monto": 5}).status_code == 201
        cierre = {"fecha": hoy_rd().isoformat(), "efectivo_contado": 50}
        assert cajero.post("/api/cierres", json=cierre).status_code == 403
        resultado = dueno.post("/api/cierres", json=cierre)
        assert resultado.status_code == 201, resultado.text
        assert resultado.json()["efectivo_esperado"] == 55
        assert resultado.json()["costo_mercancia"] == 30
        assert resultado.json()["cierre"]["diferencia"] == -5
        assert dueno.get("/api/negocio/resumen").json()["caja"]["cerrada"] is True
        assert cajero.post("/api/ventas/contado", json={
            "items": [{"producto_id": producto, "cantidad": 1}],
        }).json()["codigo"] == "DIA_CERRADO"
        assert cajero.post("/api/abonos", json={"idCliente": cliente, "monto": 1}).status_code == 409
        assert dueno.post("/api/cierres", json=cierre).json()["codigo"] == "DIA_CERRADO"
        assert dueno.post("/api/gastos", json={"descripcion": "Posterior al cierre", "monto": 1}).status_code == 409

        assert dueno.put(f"/api/usuarios/{id_dueno}", json={"activo": False}).json()["codigo"] == "ULTIMO_DUENO"
        assert dueno.put(f"/api/usuarios/{id_cajero}", json={"activo": False}).status_code == 200
        assert cajero.get("/api/clientes").status_code == 401
        assert dueno.post("/api/auth/logout").status_code == 204
        assert dueno.get("/api/clientes").status_code == 401

    motor().dispose()
    motor.cache_clear()
