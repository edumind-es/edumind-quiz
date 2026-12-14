"""Entorno de Alembic: usa el mismo motor y los mismos modelos que la app."""
import sys
from pathlib import Path

from alembic import context

# Permite ejecutar `alembic` desde backend/ sin instalar el paquete
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(RAIZ / ".env")

from app.core.database import Base, engine  # noqa: E402
import app.domains.modelos  # noqa: E402,F401  (registra todas las tablas)

target_metadata = Base.metadata


def run_migrations_online() -> None:
    with engine.connect() as conexion:
        context.configure(
            connection=conexion,
            target_metadata=target_metadata,
            # SQLite no sabe alterar columnas: Alembic recrea la tabla cuando hace falta
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("Las migraciones se ejecutan siempre contra la base de datos (sin modo offline).")
run_migrations_online()
