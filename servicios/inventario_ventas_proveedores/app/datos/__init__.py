# Responsable: Miguelangel. Conexión a SQL Server (lee DATABASE_URL, como Fiado.Api/Datos/ConexionBaseDatos.cs).
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Busca el .env en la raíz del repo (4 carpetas arriba de este archivo)
load_dotenv(Path(__file__).resolve().parents[4] / ".env")

def _mejor_driver() -> str:
    """Usa el driver ODBC más nuevo instalado (18, 17 o el 'SQL Server' que trae Windows)."""
    import pyodbc
    for nombre in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if nombre in pyodbc.drivers():
            return nombre
    raise RuntimeError("No hay driver ODBC de SQL Server instalado (instala 'ODBC Driver 18 for SQL Server').")


def _a_odbc(ado: str) -> str:
    partes = dict(p.split("=", 1) for p in ado.strip().strip(";").split(";") if "=" in p)
    servidor = partes.get("Server", "").replace("tcp:", "")
    return (
        f"DRIVER={{{os.getenv('ODBC_DRIVER') or _mejor_driver()}}};"
        f"SERVER={servidor};DATABASE={partes.get('Initial Catalog')};"
        f"UID={partes.get('User ID')};PWD={partes.get('Password')};"
        "TrustServerCertificate=yes;"
    )

url = os.getenv("DATABASE_URL")
if not url:
    raise RuntimeError("Falta DATABASE_URL. Copia .env.example como .env")

from urllib.parse import quote_plus
engine = create_engine("mssql+pyodbc:///?odbc_connect=" + quote_plus(_a_odbc(url)))
Sesion = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

def obtener_db():
    db = Sesion()
    try:
        yield db
    finally:
        db.close()