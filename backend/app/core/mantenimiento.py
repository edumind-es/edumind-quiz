"""Tareas que el servidor hace solo, una vez al día y al arrancar:

1. Copia de seguridad de la base de datos (solo SQLite), con rotación.
2. Purga de las partidas caducadas: las no archivadas de cursos anteriores.

La copia va antes que la purga: si algo se borra por error, la copia de ese
día todavía lo tiene.
"""
import asyncio
import logging
import os
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from app.core.config import BACKUP_DIR, BACKUP_KEEP, DIA_DE_PURGA
from app.core.database import ES_SQLITE, SessionLocal, engine

registro = logging.getLogger("edumind_quiz.mantenimiento")
PREFIJO_COPIA = "edumind_quiz-"


# ---------------- Caducidad ---------------- #

def fecha_de_purga(creada: Optional[date]) -> Optional[date]:
    """Día en que caduca una partida creada en `creada`: el primer día de purga
    posterior a su creación. None si la purga está desactivada."""
    if DIA_DE_PURGA is None or creada is None:
        return None
    mes, dia = DIA_DE_PURGA
    candidata = date(creada.year, mes, dia)
    return candidata if candidata > creada else date(creada.year + 1, mes, dia)


def purgar(hoy: Optional[date] = None) -> int:
    """Borra las partidas no archivadas cuya fecha de purga ya ha llegado.
    Devuelve cuántas ha borrado. Las archivadas no caducan nunca."""
    from app.domains.classroom.models import Proposal

    if DIA_DE_PURGA is None:
        return 0
    hoy = hoy or datetime.now(timezone.utc).date()
    borradas = 0
    with SessionLocal() as db:
        candidatas = db.query(Proposal).filter(Proposal.archived.is_(False), Proposal.created_at.isnot(None)).all()
        for partida in candidatas:
            caduca = fecha_de_purga(partida.created_at.date())
            if caduca is not None and caduca <= hoy:
                db.delete(partida)
                borradas += 1
        db.commit()
    if borradas:
        registro.info("Purga de fin de curso: %s partidas borradas", borradas)
    return borradas


# ---------------- Copias de seguridad ---------------- #

def carpeta_de_copias() -> Optional[Path]:
    if not ES_SQLITE or BACKUP_KEEP == 0:
        return None
    origen = engine.url.database
    if not origen or origen == ":memory:":
        return None
    return Path(BACKUP_DIR) if BACKUP_DIR else Path(origen).resolve().parent / "backups"


def copia_de_seguridad(hoy: Optional[date] = None) -> Optional[Path]:
    """Copia coherente de la base (aunque se esté escribiendo en ella) y rotación.
    Una por día: si se repite el mismo día, se sobrescribe."""
    carpeta = carpeta_de_copias()
    if carpeta is None:
        return None
    hoy = hoy or datetime.now(timezone.utc).date()
    carpeta.mkdir(parents=True, exist_ok=True)
    os.chmod(carpeta, 0o700)
    destino = carpeta / f"{PREFIJO_COPIA}{hoy:%Y%m%d}.db"
    temporal = destino.with_suffix(".tmp")
    origen = sqlite3.connect(engine.url.database)
    copia = sqlite3.connect(temporal)
    try:
        origen.backup(copia)
    finally:
        copia.close()
        origen.close()
    os.chmod(temporal, 0o600)
    temporal.replace(destino)

    antiguas = sorted(carpeta.glob(f"{PREFIJO_COPIA}*.db"))[:-BACKUP_KEEP]
    for vieja in antiguas:
        vieja.unlink()
    return destino


# ---------------- Bucle diario ---------------- #

def mantenimiento() -> None:
    """Una pasada completa. Ningún fallo aquí debe tumbar el servidor."""
    try:
        copia_de_seguridad()
    except Exception:
        registro.exception("No se pudo hacer la copia de seguridad")
    try:
        purgar()
    except Exception:
        registro.exception("No se pudo ejecutar la purga")


async def bucle_diario() -> None:
    while True:
        await asyncio.to_thread(mantenimiento)
        await asyncio.sleep(24 * 60 * 60)
