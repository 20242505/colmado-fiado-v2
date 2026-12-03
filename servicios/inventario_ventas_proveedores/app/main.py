# Responsable: Miguelangel. Punto de entrada FastAPI (app, CORS, puerto 5002, rutas incluidas).
from fastapi import FastAPI
from app.rutas import productos, proveedores, ventas

app = FastAPI(title="Servicio Inventario, Ventas y Proveedores")

app.include_router(productos.router)
app.include_router(ventas.router)
app.include_router(proveedores.router)