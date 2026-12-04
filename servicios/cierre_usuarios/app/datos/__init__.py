# Responsable: Pedro Eusebio. Conexión a SQL Server (lee DATABASE_URL del .env de la raíz, como los otros servicios).
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# El .env está en la raíz del repo (4 carpetas arriba de este archivo).
load_dotenv(Path(__file__).resolve().parents[4] / ".env")


def _mejor_driver() -> str:
    """Usa el driver ODBC más nuevo instalado (18, 17 o el 'SQL Server' que trae Windows)."""
    import pyodbc
    instalados = pyodbc.drivers()
    for nombre in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if nombre in instalados:
            return nombre
    raise RuntimeError("No hay driver ODBC de SQL Server instalado (instala 'ODBC Driver 18 for SQL Server').")


def _url_sqlalchemy() -> str:
    """DATABASE_URL viene en formato ADO.NET (ver docs/guia_equipo.md, sección 4);
    pyodbc necesita su propia cadena, así que se arma aquí con las mismas piezas."""
    crudo = os.getenv("DATABASE_URL", "")
    if not crudo:
        raise RuntimeError("Falta DATABASE_URL: copia .env.example a .env en la raíz del repo.")

    partes = dict(p.split("=", 1) for p in crudo.strip().strip(";").split(";") if "=" in p)
    servidor = partes.get("Server", "localhost,1433").replace("tcp:", "")
    driver = os.getenv("ODBC_DRIVER") or _mejor_driver()
    cadena_odbc = (
        f"DRIVER={{{driver}}};SERVER={servidor};DATABASE={partes.get('Initial Catalog', 'colmado')};"
        f"UID={partes.get('User ID', 'sa')};PWD={partes.get('Password', '')};TrustServerCertificate=yes;"
    )
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(cadena_odbc)


# use_setinputsizes=False: el driver ODBC viejo de Windows falla (HY104) si SQLAlchemy declara
# el tamaño de cada parámetro; los drivers 17/18 funcionan igual con o sin esto.
engine = create_engine(_url_sqlalchemy(), pool_pre_ping=True, use_setinputsizes=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
