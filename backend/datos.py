import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session

from backend.servicios.excepciones import ErrorNegocio

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Base(DeclarativeBase):
    pass


@lru_cache(maxsize=1)
def motor():
    raw = os.getenv("COLMADO_DATABASE_URL")
    if not raw:
        raise ErrorNegocio("Falta configurar la conexión con PostgreSQL.", "BASE_NO_CONFIGURADA", 503)
    url = make_url(raw).set(drivername="postgresql+psycopg")
    if url.host not in {"localhost", "127.0.0.1", "::1"} and "sslmode" not in url.query:
        url = url.update_query_dict({"sslmode": "require"})
    return create_engine(
        url,
        connect_args={"prepare_threshold": None, "connect_timeout": 5},
        execution_options={"schema_translate_map": {None: "colmado"}},
        pool_size=1,
        max_overflow=0,
        pool_timeout=10,
        pool_recycle=240,
        pool_pre_ping=True,
        hide_parameters=True,
    )


def get_db():
    with Session(motor(), expire_on_commit=False) as db:
        yield db
