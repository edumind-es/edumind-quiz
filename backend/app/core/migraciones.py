"""Pone la base de datos al día al arrancar, sin pasos manuales.

- Base nueva: crea todas las tablas aplicando las migraciones.
- Base anterior a la 0.3.0 (creada sin Alembic): se marca como «migración
  inicial» sin tocar sus datos y se aplican las migraciones posteriores.
- Base ya gestionada: aplica solo lo que falte.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.database import engine

RAIZ_BACKEND = Path(__file__).resolve().parents[2]
REVISION_INICIAL = "0001"


def _configuracion() -> Config:
    cfg = Config(str(RAIZ_BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ_BACKEND / "migrations"))
    return cfg


def migrar() -> None:
    cfg = _configuracion()
    tablas = set(inspect(engine).get_table_names())
    if "users" in tablas and "alembic_version" not in tablas:
        command.stamp(cfg, REVISION_INICIAL)
    command.upgrade(cfg, "head")
