# Responsable: Miguelangel. Punto de entrada FastAPI (app, CORS, puerto 5002, rutas incluidas).
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.rutas import productos, proveedores, ventas

app = FastAPI(title="Servicio Inventario, Ventas y Proveedores")

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(productos.router)
app.include_router(ventas.router)
app.include_router(proveedores.router)